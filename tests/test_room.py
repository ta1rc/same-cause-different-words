"""The room simulation must agree with the formulas quoted in the paper."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import room  # noqa: E402


def test_both_ends_formula_matches_direct_sampling():
    rng = np.random.default_rng(0)
    q, n = 0.9, 100_000
    front, back = rng.random((n, room.LENGTH)) < q, rng.random((n, room.LENGTH)) < q
    first_bad = np.where(front.all(1), room.LENGTH, (~front).argmax(1))
    last_bad = np.where(back.all(1), -1, room.LENGTH - 1 - (~back)[:, ::-1].argmax(1))
    assert abs((first_bad > last_bad).mean() - room.plateau_both(q)) < 0.01


def test_reading_everything_always_solves_and_planted_chain_connects():
    needs, produces, _, chain = room.room(np.random.default_rng(1))
    assert (produces[chain[:-1]] == needs[chain[1:]]).all()
    assert all(1 <= c <= room.PAGES for c in room.trial(3).values())
