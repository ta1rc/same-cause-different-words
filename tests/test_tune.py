import pytest

torch = pytest.importorskip("torch")
from samecause.tune import Encoder, Upper, pair_loss, rate, sliced_step, top_layers  # noqa: E402


def test_loss_is_lower_when_pairs_line_up():
    e = torch.eye(4)
    assert pair_loss(e, e) < 0.01 < pair_loss(e, e.roll(1, 0))


def test_slices_give_the_same_gradient_as_one_big_batch():
    torch.manual_seed(0)
    data = {str(i): torch.randn(6) for i in range(20)}
    net = torch.nn.Linear(6, 5)

    def encode(texts):
        return torch.nn.functional.normalize(net(torch.stack([data[t] for t in texts])), dim=1)

    new, old = [str(i) for i in range(10)], [str(i) for i in range(10, 20)]
    whole = pair_loss(encode(new), encode(old))
    whole.backward()
    want = net.weight.grad.clone()
    net.zero_grad()
    assert sliced_step(encode, new, old, slice_size=3) == pytest.approx(float(whole.detach()), abs=1e-6)
    assert torch.allclose(net.weight.grad, want, atol=1e-6)


def test_only_the_top_layers_are_trained():
    net = torch.nn.Sequential(torch.nn.Linear(2, 2), torch.nn.ModuleList([torch.nn.Linear(2, 2) for _ in range(3)]))
    assert len(top_layers(net, 1)) == 2
    assert [p.requires_grad for p in net.parameters()] == [False] * 6 + [True] * 2


def test_rate_warms_up_then_falls():
    r = [rate(i, 20) for i in range(20)]
    assert r[0] == 0.5 and max(r) == r[1] == 1.0 and r[-1] < 0.1 and r[1:] == sorted(r[1:], reverse=True)


def test_keeping_the_frozen_part_changes_nothing():
    transformers = pytest.importorskip("transformers")
    torch.manual_seed(0)
    config = transformers.AutoConfig.for_model("nomic_bert", vocab_size=50, hidden_size=16, num_hidden_layers=4,
                                               num_attention_heads=2, intermediate_size=32)
    e = Encoder.__new__(Encoder)
    e.net, e.prefixes, e.pool = transformers.AutoModel.from_config(config).eval(), ("", ""), "mean"

    class Batch(dict):
        def to(self, _):
            return self

    def words(texts, max_length, **_):  # one token per letter, padded to 64
        ids = torch.zeros(len(texts), 64, dtype=torch.long)
        mask = torch.zeros_like(ids)
        for i, t in enumerate(texts):
            row = [ord(c) % 50 for c in t[:max_length]]
            ids[i, :len(row)], mask[i, :len(row)] = torch.tensor(row), 1
        return Batch(input_ids=ids, attention_mask=mask)

    e.words = words
    texts = ["terminal", "git", "blank window", "slow"]
    upper = Upper(e, 1)
    upper.prepare(texts, 64)
    assert torch.allclose(e(texts, 64), upper(texts), atol=1e-3)
    assert len(e.net.layers) == 4 and torch.allclose(e(texts, 64), upper(texts), atol=1e-3)  # the model is put back together
