"""Train the search model on 2020 duplicates and choose settings on late-2020 cases. Rules are in DESIGN.md.

Usage: uv run --group train scripts/train_search.py base            score the untouched model and the linear layer
       uv run --group train scripts/train_search.py tune RATE SEED  train the top layers, scoring after 2 and 4 passes
       uv run --group train scripts/train_search.py history SEED    the same at 2e-5 for 2 passes, learning from 2018 on
Nothing here reads a 2021 report except to keep its cause out of training.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

from plan_training import ROOT, load
from samecause.evaluate import recall_at_k
from samecause.training import VALIDATE_FROM, batches
from samecause.tune import LEARN, Encoder, Upper, pair_loss, rate, sliced_step, top_layers

OUT = ROOT / "data/models"
CHUNK = 16  # batches whose frozen part is worked out together
OUT.mkdir(parents=True, exist_ok=True)
reports, plan = load()
text = {n: f"{r.title}\n{r.body}" for n, r in reports.items()}
pool = sorted((n for n, r in reports.items() if r.created >= VALIDATE_FROM), key=lambda n: (reports[n].created, n))
place = {n: i for i, n in enumerate(pool)}


def score(query: dict[int, np.ndarray], documents: np.ndarray) -> dict:
    ranks = []
    for c in plan.validate:
        order = np.argsort(-(documents[:place[c.query]] @ query[c.query]), kind="stable")
        ranks.append(1 + next(i for i, j in enumerate(order) if pool[j] in c.answers))
    r = np.array(ranks)
    return {"R@1": (r <= 1).mean(), "R@10": (r <= 10).mean(), "R@50": (r <= 50).mean(), "MRR": (1 / r).mean(), "ranks": ranks}


def record(name: str, result: dict) -> None:
    file = OUT / f"validation_{name}.json"
    file.write_text(json.dumps({k: v if k == "ranks" else float(v) for k, v in result.items()}))
    print(f"{name:22}" + "".join(f"  {k} {result[k]:.3f}" for k in ("R@1", "R@10", "R@50", "MRR")), flush=True)


def read_pool(encoder) -> tuple[dict, np.ndarray]:
    asked = [c.query for c in plan.validate]
    return (dict(zip(asked, encoder.read([text[n] for n in asked], "query"))), encoder.read([text[n] for n in pool], "document"))


def base() -> None:
    encoder = Encoder()
    query, documents = read_pool(encoder)
    record("untouched", score(query, documents))
    used = [n for ms in plan.train.values() for n in ms]
    side = {s: dict(zip(used, encoder.read([text[n] for n in used], s))) for s in ("query", "document")}
    torch.manual_seed(0)
    layer = torch.nn.Linear(768, 768, bias=False)
    torch.nn.init.eye_(layer.weight)
    optimiser = torch.optim.AdamW(layer.parameters(), lr=1e-3, weight_decay=0)
    turn = lambda v: torch.nn.functional.normalize(layer(torch.tensor(np.stack(v))), dim=1)
    for epoch in range(10):
        for b in batches(plan.train, 32, epoch):
            optimiser.zero_grad()
            pair_loss(turn([side["query"][n] for n, _ in b]), turn([side["document"][o] for _, o in b])).backward()
            optimiser.step()
    with torch.no_grad():
        record("linear layer", score(dict(zip(query, turn(list(query.values())).numpy())), turn(list(documents)).numpy()))


def tune(speed: float, seed: int, passes: int = 4, train=plan.train, text=text, tag: str = "") -> None:
    torch.manual_seed(seed)
    encoder = Encoder()
    trained = top_layers(encoder.net, 4)
    optimiser = torch.optim.AdamW(trained, lr=speed, weight_decay=0.01)
    todo = [batches(train, 32, 1000 * seed + e) for e in range(passes)]
    total, step, start = sum(map(len, todo)), 0, time.time()
    query, document = encoder.prefixes
    new, old = lambda n: query + text[n][:6000], lambda n: document + text[n][:6000]
    upper = Upper(encoder, 4)
    print(f"{len(train)} causes, {total} steps", flush=True)
    for epoch, made in enumerate(todo, 1):
        losses = []
        for i, b in enumerate(made):
            if i % CHUNK == 0:  # keep only the next few batches in memory
                upper.kept.clear()
                upper.prepare([f(n) for later in made[i:i + CHUNK] for pair in later for f, n in zip((new, old), pair)], LEARN)
            for g in optimiser.param_groups:
                g["lr"] = speed * rate(step, total)
            losses.append(sliced_step(upper, [new(n) for n, _ in b], [old(o) for _, o in b]))
            torch.nn.utils.clip_grad_norm_(trained, 1.0)
            optimiser.step()
            optimiser.zero_grad()
            step += 1
        print(f"pass {epoch}: loss {np.mean(losses):.3f}, {time.time() - start:.0f}s", flush=True)
        if epoch % 2 == 0:
            name = f"{tag}{speed:g}_seed{seed}_pass{epoch}"
            torch.save({k: v.cpu() for k, v in encoder.net.state_dict().items() if k.startswith(tuple(f"layers.{i}." for i in range(8, 12)))},
                       OUT / f"{name}.pt")
            record(name, score(*read_pool(encoder)))


if __name__ == "__main__":
    if sys.argv[1] == "base":
        base()
    elif sys.argv[1] == "tune":
        tune(float(sys.argv[2]), int(sys.argv[3]))
    elif sys.argv[1] == "history":
        more, longer = load(history=True)  # the validation cases stay exactly the ones used above
        assert not {n for ms in longer.train.values() for n in ms} & {n for c in plan.validate for n in (c.query, *c.answers)}
        tune(2e-5, int(sys.argv[2]), 2, longer.train, {n: f"{r.title}\n{r.body}" for n, r in more.items()}, "history_")
    else:
        raise SystemExit(__doc__)
