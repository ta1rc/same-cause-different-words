import numpy as np

from samecause.learn import fit, held_out, scale


def made_up(useful: int, count=40, seed=0):
    rng = np.random.default_rng(seed)
    cases = []
    for _ in range(count):
        x, hit = rng.normal(size=(10, 3)), np.zeros(10, bool)
        hit[rng.integers(10)] = True
        x[hit, useful] += 3
        cases.append((scale(x), hit))
    return cases, list(range(count))


def first_place(cases, scores):
    return np.mean([hit[np.argmax(s)] for (_, hit), s in zip(cases, scores)])


def test_learns_which_clue_to_trust():
    cases, causes = made_up(useful=2)
    w = fit(cases, causes)
    assert w[2] > 3 * abs(w[1])
    assert first_place(cases, held_out(cases, causes)) > first_place(cases, held_out(cases, causes, 0)) + .3


def test_with_no_examples_it_trusts_search():
    cases, causes = made_up(useful=0)
    for (x, _), s in zip(cases, held_out(cases, causes, 0)):
        assert np.allclose(s, x[:, 0])


def test_a_case_never_teaches_itself():
    cases, causes = made_up(useful=1, count=6)
    before = held_out(cases, causes)[0]
    x, hit = cases[0]
    changed = [(x, np.roll(hit, 1))] + cases[1:]
    assert np.allclose(before, held_out(changed, causes)[0])


def test_unknown_clue_is_neutral():
    x = scale(np.array([[1., np.nan], [2., 5.], [3., 7.]]))
    assert x[0, 1] == 0 and x[2, 1] > 0
