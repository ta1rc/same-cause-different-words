"""When is it worth calling the stronger model? Exploratory, DEVELOPMENT cases only, chosen after seeing earlier results.

The local method answers every case. The cases where its best two candidates are closest go to Claude.
Usage: uv run scripts/cascade.py   (after run_learned.py and blind_claude.py score; uses saved outputs only)
"""
import json
from pathlib import Path

import numpy as np

from samecause.compare import compare, note
from samecause.data import load_reports
from samecause.embed import embed_cached
from samecause.learn import held_out, scale
from samecause.percept import read

ROOT = Path(__file__).parents[1]
CACHE = ROOT / "data/cache"


def no_model(*_):
    raise SystemExit("a saved model answer is missing")


reports = load_reports(ROOT / "data/raw/vscode_2021q1")
cases = json.loads((ROOT / "data/interim/baseline_dev.json").read_text())
judged = [c for c in cases if set(c["answers"]) & set(c["B meaning"][:10])]
need = list(dict.fromkeys(n for c in judged for n in [c["query"], *c["B meaning"][:10]]))
plain = {n: read("plain", reports[n], CACHE / "percept", None) for n in need}
text = {("full", n): f"{reports[n].title}\n{reports[n].body}" for n in need} | {("sum", n): plain[n]["summary"] for n in need}
vector = {s: dict(zip(text, embed_cached([f"search_{s}: {t}" for t in text.values()], CACHE / "embeddings"))) for s in ("query", "document")}
notes = {n: note("plain", plain[n]) for n in need}
data, hits = [], []
for c in judged:
    q, top = c["query"], c["B meaning"][:10]
    got = compare("plain", q, top, notes, CACHE / "compare", no_model)
    data.append((scale(np.array([[vector["query"]["full", q] @ vector["document"]["full", n],
                                  vector["query"]["sum", q] @ vector["document"]["sum", n], got[n]] for n in top], float)),
                 np.array([n in c["answers"] for n in top])))
scores = held_out(data, [c["group"] for c in judged])
local = np.array([h[int(np.argmax(s))] for s, (_, h) in zip(scores, data)], float)
margin = np.array([np.diff(np.sort(s)[-2:])[0] for s in scores])
blind = json.loads((ROOT / "data/interim/blind_dev.json").read_text())
claude = dict(zip(blind["queries"], blind["result"]["F"]))
claude = np.array([claude[c["query"]] for c in judged])
old = json.loads((ROOT / "data/interim/learned_dev.json").read_text())
saved = dict(zip(old["queries"], old["result"]["control, learned"]))
assert local.tolist() == [saved[c["query"]] for c in judged], "does not reproduce the saved control"

order = np.argsort(margin)
curve = []
for sent in range(len(judged) + 1):
    use = np.zeros(len(judged), bool)
    use[order[:sent]] = True
    curve.append(float(np.where(use, claude, local).sum() / len(cases)))
print(f"{len(judged)} cases with the match in the top 10; accuracy over all {len(cases)}")
for share in (0, .1, .2, .25, .3, .4, .5, .6, .75, 1):
    k = round(share * len(judged))
    print(f"send {share:4.0%} ({k:2}): {curve[k]:.3f}   random choice {curve[0] + (curve[-1] - curve[0]) * k / len(judged):.3f}")
half = len(order) // 2
print("local accuracy, close calls against clear ones:", local[order[:half]].mean().round(2), local[order[half:]].mean().round(2))
rng = np.random.default_rng(0)
line = np.linspace(curve[0], curve[-1], len(curve))
gap = np.mean(np.array(curve) - line)
null = []
for _ in range(5000):
    o = rng.permutation(len(judged))
    null.append(np.mean(np.concatenate([[0], np.cumsum((claude - local)[o])]) / len(cases) + curve[0] - line))
print(f"mean lift over random choice {gap:+.3f}; random orders do as well {np.mean(np.array(null) >= gap):.3f} of the time")
(ROOT / "data/interim/cascade.json").write_text(json.dumps({"curve": curve, "judged": len(judged)}))
