import numpy as np

from samecause.discover import check_extra, choose, halves
from samecause.learn import scale


def test_halves_never_share_a_cause():
    a, b = halves([1, 1, 2, 3, 4, 5])
    assert not a & b and a | b == {1, 2, 3, 4, 5}


def test_keeps_the_useful_question_and_drops_noise():
    rng = np.random.default_rng(0)
    clues, hits = [], []
    for _ in range(30):
        x, hit = rng.normal(size=(10, 4)), np.zeros(10, bool)
        hit[rng.integers(10)] = True
        x[hit, 2] += 3
        clues.append(scale(x)); hits.append(hit)
    kept = choose(clues, hits, list(range(30)), base=[0], extra=[1, 2, 3])
    assert kept[:2] == [0, 2]


def test_extra_answers_need_a_quote_and_unstated_is_unknown():
    raw = {"pattern_quote": "every time", "pattern": "always", "recovery_quote": "restart fixes it", "recovery": "restart",
           "stage_quote": "", "stage": "partly", "kind": "looks wrong", "scope": "not stated"}
    kept = check_extra(raw, "It breaks every time.")
    assert kept == {"pattern": "always", "recovery": "", "stage": "", "kind": "looks wrong", "scope": ""}
