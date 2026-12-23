"""Two-step judges with learned weights, DEVELOPMENT cases only. Rules are in DESIGN.md, written before any result.

Usage: uv run scripts/run_learned.py   (run scripts/read_reports.py first)
"""
import json
from pathlib import Path

import numpy as np

from samecause.compare import compare, note
from samecause.data import load_reports
from samecause.embed import embed_cached
from samecause.learn import fit, held_out, scale
from samecause.percept import FACTS, LENSES, check, clean, read

ROOT = Path(__file__).parents[1]
CACHE = ROOT / "data/cache"
reports = load_reports(ROOT / "data/raw/vscode_2021q1")
cases = json.loads((ROOT / "data/interim/baseline_dev.json").read_text())
judged = [c for c in cases if set(c["answers"]) & set(c["B meaning"][:10])]
need = list(dict.fromkeys(n for c in judged for n in [c["query"], *c["B meaning"][:10]]))
raw = {k: {n: read(k, reports[n], CACHE / "percept", None) for n in need} for k in ("plain", "lenses")}
missing = [n for n in need if raw["plain"][n] is None or raw["lenses"][n] is None]
if missing:
    raise SystemExit(f"{len(missing)} reports not read yet, e.g. {missing[:5]}. Run scripts/read_reports.py")
kept = {n: check(raw["lenses"][n], clean(reports[n])) for n in need}
for f in FACTS:
    said = sum(bool(raw["lenses"][n][f].strip()) for n in need)
    print(f"{f:9} filled {said:4}, dropped for a bad quote {said - sum(bool(kept[n][f]) for n in need)}")

text = {("full", n): f"{reports[n].title}\n{reports[n].body}" for n in need}
text |= {("summary", n): raw["plain"][n]["summary"] for n in need} | {(f, n): kept[n][f] for n in need for f in LENSES}
known = [k for k in text if text[k].strip()]
vector = {side: dict(zip(known, embed_cached([f"search_{side}: {text[k]}" for k in known], CACHE / "embeddings")))
          for side in ("query", "document")}


def like(q, d) -> float:
    return float(vector["query"][q] @ vector["document"][d]) if q in vector["query"] and d in vector["document"] else np.nan


notes = {k: {n: note(k, raw["plain"][n] if k == "plain" else kept[n]) for n in need} for k in ("plain", "lenses")}
PAIRS = {"search": ("full", "full"), "summary": ("summary", "summary"), "happened": ("happened", "happened"),
         "when": ("when", "when"), "not_when": ("not_when", "when"), "missing": ("missing", "full"), "part": ("part", "part")}
clue = {name: [] for name in [*PAIRS, "same_problem", "one_fix"]}
for i, c in enumerate(judged, 1):
    q, top = c["query"], c["B meaning"][:10]
    for name, (a, b) in PAIRS.items():
        clue[name].append([like((a, q), (b, n)) for n in top])
    for name, kind in (("same_problem", "plain"), ("one_fix", "lenses")):
        got = compare(kind, q, top, notes[kind], CACHE / "compare")
        clue[name].append([got[n] for n in top])
    if i % 20 == 0:
        print("compared", i, flush=True)

hits = [np.array([n in c["answers"] for n in c["B meaning"][:10]]) for c in judged]
causes = [c["group"] for c in judged]
SETS = {"control": ["search", "summary", "same_problem"], "two lenses": ["search", "happened", "when"],
        "all lenses": ["search", "happened", "when", "not_when", "missing", "part", "one_fix"]}
data = {s: [(scale(np.column_stack([clue[n][i] for n in names]).astype(float)), hits[i]) for i in range(len(judged))]
        for s, names in SETS.items()}


def right(scores) -> np.ndarray:
    return np.array([float(h[int(np.argmax(s))]) for h, s in zip(hits, scores, strict=True)])


where = {c["query"]: i for i, c in enumerate(judged)}


def everyone(values) -> np.ndarray:
    """A match outside the top 10 counts as a miss for every system."""
    return np.array([values[where[c["query"]]] if c["query"] in where else 0. for c in cases])


result = {"search": everyone(np.array([float(h[0]) for h in hits]))}
for s in SETS:
    signs = np.array([-1. if n == "not_when" else 1. for n in SETS[s]])
    result[f"{s}, equal"] = everyone(right([x @ signs for x, _ in data[s]]))
    result[f"{s}, learned"] = everyone(right(held_out(data[s], causes)))
overlap, group = np.array([c["overlap"] for c in cases]), np.array([c["group"] for c in cases])
groups = np.unique(group)
print(f"\nmatch in FIRST place, {len(cases)} cases   all  below .2  .2 and up  by cause")
for name, v in result.items():
    print(f"{name:32}{v.mean():9.2f}{v[overlap < .2].mean():10.2f}{v[overlap >= .2].mean():11.2f}"
          f"{np.mean([v[group == g].mean() for g in groups]):10.2f}")
pick = np.random.default_rng(0).integers(0, len(groups), (5000, len(groups)))
size = np.array([(group == g).sum() for g in groups])
print()
for a, b in (("all lenses, learned", "control, learned"), ("all lenses, learned", "search"), ("control, learned", "search"),
             ("all lenses, learned", "two lenses, learned"), ("all lenses, learned", "all lenses, equal")):
    gain = np.array([(result[a] - result[b])[group == g].sum() for g in groups])
    low, high = np.percentile(gain[pick].sum(1) / size[pick].sum(1), [2.5, 97.5])
    print(f"{a} minus {b}: {gain.sum() / size.sum():+.2f} (95% range {low:+.2f} to {high:+.2f})")
print("\nlearned weights, all practice causes")
for s, names in SETS.items():
    print(f"  {s}:", dict(zip(names, fit(data[s], causes).round(2).tolist())))
print("\nlearning curve: first place after learning from N solved causes (average of 10 random picks)")
curve = {}
for s in SETS:
    curve[s] = [float(np.mean([everyone(right(held_out(data[s], causes, k, seed))).mean() for seed in range(10 if k else 1)]))
                for k in (0, 5, 10, 20, 40)] + [float(result[f"{s}, learned"].mean())]
    print(f"  {s:12}", " ".join(f"{v:.2f}" for v in curve[s]), "  (0, 5, 10, 20, 40, all others)")
(ROOT / "data/interim/learned_dev.json").write_text(json.dumps(
    {"result": {k: v.tolist() for k, v in result.items()}, "curve": curve, "queries": [c["query"] for c in cases]}))
np.savez(ROOT / "data/interim/clues_dev.npz", names=SETS["all lenses"], queries=[c["query"] for c in judged],
         clues=np.stack([np.column_stack([clue[n][i] for n in SETS["all lenses"]]) for i in range(len(judged))]).astype(float))
