"""Level 2 test: do the new questions add anything to the first six? DEVELOPMENT cases only.

Run read_reports.py, read_reports.py extra, and run_learned.py first.
For each fold, questions are chosen and weights learned without the causes being scored.
"""
import json
from pathlib import Path

import numpy as np

from samecause.data import load_reports
from samecause.discover import EXTRA_ASK, FROM_MISTAKES, FROM_NISHANT, check_extra, choose, extra_form, halves
from samecause.embed import embed_cached
from samecause.learn import fit, scale
from samecause.percept import clean, fill

ROOT = Path(__file__).parents[1]
reports = load_reports(ROOT / "data/raw/vscode_2021q1")
cases = json.loads((ROOT / "data/interim/baseline_dev.json").read_text())
judged = [c for c in cases if set(c["answers"]) & set(c["B meaning"][:10])]
need = list(dict.fromkeys(n for c in judged for n in [c["query"], *c["B meaning"][:10]]))
raw = {n: fill(EXTRA_ASK, extra_form(), reports[n], ROOT / "data/cache/percept", None) for n in need}
if any(v is None for v in raw.values()):
    raise SystemExit("New questions not answered for every report yet. Run scripts/read_reports.py extra")
kept = {n: check_extra(raw[n], clean(reports[n])) for n in need}
for f in [*FROM_NISHANT, *FROM_MISTAKES]:
    print(f"{f:9} known for {sum(bool(kept[n][f]) for n in need)} of {len(need)}")
keys = [(f, n) for f in FROM_NISHANT for n in need if kept[n][f]]
vector = {side: dict(zip(keys, embed_cached([f"search_{side}: {kept[n][f]}" for f, n in keys], ROOT / "data/cache/embeddings")))
          for side in ("query", "document")}


def alike(f, q, n):
    if not (kept[q][f] and kept[n][f]):
        return np.nan
    return float(kept[q][f] == kept[n][f]) if f in FROM_MISTAKES else float(vector["query"][f, q] @ vector["document"][f, n])


saved = np.load(ROOT / "data/interim/clues_dev.npz")
assert saved["queries"].tolist() == [c["query"] for c in judged]
extra_names = [*FROM_NISHANT, *FROM_MISTAKES]
names = saved["names"].tolist() + extra_names
clues = [scale(np.column_stack([old, [[alike(f, c["query"], n) for f in extra_names] for n in c["B meaning"][:10]]]))
         for old, c in zip(saved["clues"], judged, strict=True)]
hits = [np.array([n in c["answers"] for n in c["B meaning"][:10]]) for c in judged]
causes = [c["group"] for c in judged]
base = list(range(len(saved["names"])))
extra = list(range(len(base), len(names)))
folds = np.array_split(np.random.default_rng(1).permutation(sorted(set(causes))), 10)
six, more, picked = np.zeros(len(judged)), np.zeros(len(judged)), []
for fold in folds:
    train = [i for i, c in enumerate(causes) if c not in fold]
    pick = lambda items: [items[i] for i in train]
    chosen = choose(pick(clues), pick(hits), pick(causes), base, extra)
    picked += [names[e] for e in chosen[len(base):]]
    for out, columns in ((six, base), (more, chosen)):
        w = fit([(clues[i][:, columns], hits[i]) for i in train], pick(causes))
        for i, c in enumerate(causes):
            if c in fold:
                out[i] = hits[i][np.argmax(clues[i][:, columns] @ w)]
print("\nchosen in how many of 10 rounds:", {n: picked.count(n) for n in extra_names})
_, clean_half = halves(causes)
pairs = json.loads((ROOT / "data/interim/audit_pairs.json").read_text())[:6]
inspired = {c["group"] for c in cases for p in pairs if c["query"] == p["new"]}
unseen = clean_half - inspired  # causes that did not inspire any new question
for label, keep in (("all practice causes", set(causes)), ("causes that inspired no question", unseen)):
    rows = [i for i, c in enumerate(causes) if c in keep]
    groups = sorted({causes[i] for i in rows})
    gain = np.array([sum(more[i] - six[i] for i in rows if causes[i] == g) for g in groups])
    size = np.array([sum(causes[i] == g for i in rows) for g in groups])
    draw = np.random.default_rng(0).integers(0, len(groups), (5000, len(groups)))
    low, high = np.percentile(gain[draw].sum(1) / size[draw].sum(1), [2.5, 97.5])
    print(f"{label}: {len(rows)} cases with the match in the top 10 | six {six[rows].mean():.2f} | with new {more[rows].mean():.2f}"
          f" | difference {gain.sum() / size.sum():+.2f} (95% range {low:+.2f} to {high:+.2f})")
