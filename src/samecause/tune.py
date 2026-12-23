"""Fine-tune the search model in PyTorch so that reports of one cause sit close together.

Each batch holds pairs from different causes. For a new report, its own older report is the right answer and every
other older report in the batch is a wrong one (InfoNCE, in both directions). Only the top layers are trained.
"""
import math

import numpy as np
import torch
from torch.nn.functional import cross_entropy, normalize

NAME, REVISION = "nomic-ai/nomic-embed-text-v1.5", "e9b6763023c676ca8431644204f50c2b100d9aab"
SHARPNESS = 20.0  # 1 / temperature
READ, LEARN = 512, 256  # tokens kept when searching and when training


def device() -> str:
    if torch.backends.mps.is_available():
        torch.mps.set_per_process_memory_fraction(0.45)  # fail early instead of freezing the laptop
        return "mps"
    return "cuda" if torch.cuda.is_available() else "cpu"


class Encoder:
    def __init__(self, name: str = NAME, revision: str | None = REVISION, prefixes=("search_query: ", "search_document: "), pool="mean"):
        from transformers import AutoModel, AutoTokenizer
        self.words = AutoTokenizer.from_pretrained(name, revision=revision)
        self.net = AutoModel.from_pretrained(name, revision=revision).to(device()).eval()  # eval: no dropout, so two passes agree
        self.prefixes, self.pool = prefixes, pool

    def __call__(self, texts: list[str], keep: int) -> torch.Tensor:
        b = self.words(texts, padding=True, truncation=True, max_length=keep, pad_to_multiple_of=64, return_tensors="pt").to(self.net.device)
        h = self.net(**b).last_hidden_state.float()
        if self.pool == "first":
            return normalize(h[:, 0], dim=1)
        m = b["attention_mask"].unsqueeze(-1).float()
        return normalize((h * m).sum(1) / m.sum(1), dim=1)

    def load(self, file) -> "Encoder":
        """Put trained top layers back into the model. A name or shape that does not fit is an error, never skipped."""
        trained = torch.load(file, map_location="cpu", weights_only=True)
        if not trained or set(trained) - set(self.net.state_dict()):
            raise ValueError(f"{file} does not hold layers of this model")
        self.net.load_state_dict(trained, strict=False)
        return self

    def read(self, texts: list[str], side: str, keep: int = READ, size: int = 32) -> np.ndarray:
        """Vectors for many texts. Similar lengths go together, which wastes less work on padding."""
        prefix = self.prefixes[side == "document"]
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        out = np.zeros((len(texts), self.net.config.hidden_size), dtype=np.float32)
        with torch.no_grad():
            for i in range(0, len(order), size):
                rows = order[i:i + size]
                out[rows] = self([prefix + texts[j][:6000] for j in rows], keep).cpu().numpy()
        return out


def pair_loss(new: torch.Tensor, old: torch.Tensor) -> torch.Tensor:
    """Row i of `new` belongs with row i of `old`, and with no other row."""
    s, right = new @ old.T * SHARPNESS, torch.arange(len(new), device=new.device)
    return (cross_entropy(s, right) + cross_entropy(s.T, right)) / 2


def sliced_step(encode, new: list[str], old: list[str], slice_size: int = 8) -> float:
    """Same gradient as one big batch, in small slices: read everything, find how each vector should move, then
    read again slice by slice and push that back into the weights."""
    texts = new + old
    with torch.no_grad():
        flat = torch.cat([encode(texts[i:i + slice_size]) for i in range(0, len(texts), slice_size)])
    flat = flat.detach().requires_grad_()
    loss = pair_loss(flat[:len(new)], flat[len(new):])
    pull, = torch.autograd.grad(loss, flat)
    for i in range(0, len(texts), slice_size):
        (encode(texts[i:i + slice_size]) * pull[i:i + slice_size]).sum().backward()
    return float(loss.detach())


def top_layers(net, count: int) -> list[torch.nn.Parameter]:
    """Freeze everything except the last `count` layers."""
    for p in net.parameters():
        p.requires_grad = False
    layers = next(m for m in net.modules() if isinstance(m, torch.nn.ModuleList))
    chosen = [p for layer in layers[-count:] for p in layer.parameters()]
    for p in chosen:
        p.requires_grad = True
    return chosen


def rate(step: int, total: int, warm: float = 0.1) -> float:
    """Rise for the first tenth, then fall to zero."""
    first = max(1, math.ceil(total * warm))
    return (step + 1) / first if step < first else max(0.0, (total - step) / max(1, total - first))


class Given(torch.nn.Module):
    """Stands in for the model's first part and returns what that part already worked out."""
    ready = None

    def forward(self, *_, **__):
        return self.ready


class Upper:
    """The trained top layers only. The frozen part never changes, so its output is worked out once per text and kept."""

    def __init__(self, encoder: Encoder, count: int):
        self.encoder, net = encoder, encoder.net
        self.all, self.first = net.layers, net.embeddings
        self.low, self.top, self.given = net.layers[:-count], net.layers[-count:], Given()
        self.kept: dict[str, torch.Tensor] = {}

    def prepare(self, texts: list[str], keep: int, size: int = 32) -> None:
        net = self.encoder.net
        net.layers = self.low
        todo = sorted(set(texts) - set(self.kept), key=len)
        with torch.no_grad():
            for i in range(0, len(todo), size):
                b = self.encoder.words(todo[i:i + size], padding=True, truncation=True, max_length=keep, pad_to_multiple_of=64, return_tensors="pt").to(net.device)
                h = net(**b).last_hidden_state.half().cpu()
                for text, row, m in zip(todo[i:i + size], h, b["attention_mask"].sum(1).tolist()):
                    self.kept[text] = row[:m].clone()
        net.layers = self.all

    def __call__(self, texts: list[str]) -> torch.Tensor:
        net = self.encoder.net
        rows = [self.kept[t] for t in texts]
        longest = -(-max(map(len, rows)) // 64) * 64  # round up, as the tokenizer does
        h, m = torch.zeros(len(rows), longest, rows[0].shape[1]), torch.zeros(len(rows), longest, dtype=torch.long)
        for i, row in enumerate(rows):
            h[i, :len(row)], m[i, :len(row)] = row.float(), 1
        self.given.ready, m = h.to(net.device), m.to(net.device)
        net.embeddings, net.layers = self.given, self.top
        try:
            out = net(input_ids=torch.zeros_like(m), attention_mask=m).last_hidden_state.float()
        finally:
            net.embeddings, net.layers = self.first, self.all
        w = m.unsqueeze(-1).float()
        return normalize((out * w).sum(1) / w.sum(1), dim=1)
