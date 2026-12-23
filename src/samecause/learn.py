"""Learn how much to trust each clue, from past reports whose true match is known.

Every candidate gets a score: the sum of weight x clue. Training raises the weights that lift true matches
above the other candidates. It starts from "trust search only" and needs evidence to move away from that.
"""
import numpy as np

PULL = 1.0  # strength of the pull back to the start; fixed before seeing results


def scale(clues: np.ndarray) -> np.ndarray:
    """Compare candidates only with each other. An unknown clue (nan) becomes 0: no evidence either way."""
    out = np.zeros_like(clues, dtype=float)
    for j in range(clues.shape[1]):
        known = ~np.isnan(clues[:, j])
        spread = clues[known, j].std() if known.sum() > 1 else 0
        if spread > 1e-9:
            out[known, j] = (clues[known, j] - clues[known, j].mean()) / spread
    return out


def start(count: int) -> np.ndarray:
    """The first clue is always search."""
    return np.eye(count)[0]


def fit(cases: list[tuple[np.ndarray, np.ndarray]], causes: list[int], pull: float = PULL, steps: int = 60) -> np.ndarray:
    """cases: (scaled clues, True for each real match). Each cause counts once, however many reports it has."""
    first = start(cases[0][0].shape[1])
    w = first.copy()
    share = [1 / causes.count(c) for c in causes]

    def loss(w):
        total = pull / 2 * ((w - first) ** 2).sum()
        for (x, hit), s in zip(cases, share, strict=True):
            z = x @ w
            total += s * (np.logaddexp.reduce(z) - np.logaddexp.reduce(z[hit]))
        return total

    def slope(w):
        g = pull * (w - first)
        for (x, hit), s in zip(cases, share, strict=True):
            z = x @ w
            p = np.exp(z - np.logaddexp.reduce(z))
            q = np.where(hit, np.exp(z - np.logaddexp.reduce(z[hit])), 0)
            g = g + s * (x.T @ (p - q))
        return g

    now = loss(w)
    for _ in range(steps):
        g, size = slope(w), 1.0
        while size > 1e-8 and loss(w - size * g) > now - 1e-4 * size * (g @ g):
            size /= 2
        if size <= 1e-8:
            break
        w = w - size * g
        now = loss(w)
    return w


def held_out(cases, causes, train_causes: int | None = None, seed: int = 0) -> list[np.ndarray]:
    """Score every case with weights learned WITHOUT its own cause. Optionally learn from only a few causes."""
    scores: list = [None] * len(cases)
    for cause in dict.fromkeys(causes):
        others = [c for c in dict.fromkeys(causes) if c != cause]
        if train_causes is not None:
            others = np.random.default_rng([seed, cause]).permutation(others)[:train_causes].tolist()
        rows = [i for i, c in enumerate(causes) if c in set(others)]
        w = fit([cases[i] for i in rows], [causes[i] for i in rows]) if rows else start(cases[0][0].shape[1])
        for i, c in enumerate(causes):
            if c == cause:
                scores[i] = cases[i][0] @ w
    return scores
