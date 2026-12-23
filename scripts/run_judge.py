"""Systems D (plain judge) and E (lens judge) reorder the top 10 from B. DEVELOPMENT cases only.

Usage: uv run scripts/run_judge.py [max_cases]
Cases whose match is not in the top 10 score 0 for every system, so they are counted without asking the model.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

from samecause.data import load_reports
from samecause.judge import judge

ROOT = Path(__file__).parents[1]
reports = load_reports(ROOT / "data/raw/vscode_2021q1")
cases = json.loads((ROOT / "data/interim/baseline_dev.json").read_text())
limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(cases)
rows, asked, start = [], 0, time.time()
for c in cases:
    top, answers = c["B meaning"][:10], set(c["answers"])
    row = {"query": c["query"], "group": c["group"], "overlap": c["overlap"], "B": float(top[0] in answers), "D": 0.0, "E": 0.0}
    if answers & set(top):
        if asked == limit:
            continue
        asked += 1
        for name, kind in (("D", "plain"), ("E", "lenses")):
            order, raw = judge(kind, reports[c["query"]], [reports[n] for n in top], ROOT / "data/cache/judge")
            row |= {name: float(order[0] in answers), name + "_order": order, name + "_raw": raw}
        if asked % 10 == 0:
            print(asked, f"{time.time() - start:.0f}s", flush=True)
    rows.append(row)
print(f"judged {asked} cases in {time.time() - start:.0f}s")
if limit < len(cases):
    for r in rows:
        if "D_raw" in r: print(r["query"], {k: r[k] for k in "BDE"}, json.dumps(r["E_raw"])[:420])
    raise SystemExit
(ROOT / "data/interim/judge_dev.json").write_text(json.dumps(rows))
print(f"{'match in FIRST place':28}cases  B search  D plain  E lenses")
for label, keep in (("all", lambda r: True), ("overlap below 0.2", lambda r: r["overlap"] < .2), ("overlap 0.2 and up", lambda r: r["overlap"] >= .2)):
    s = [r for r in rows if keep(r)]
    print(f"{label:28}{len(s):5}" + "".join(f"{np.mean([r[k] for r in s]):9.2f}" for k in "BDE"))
groups = sorted({r["group"] for r in rows})
print("each cause counted once     " + f"{len(groups):5}" + "".join(f"{np.mean([np.mean([r[k] for r in rows if r['group'] == g]) for g in groups]):9.2f}" for k in "BDE"))
pick = np.random.default_rng(0).integers(0, len(groups), (5000, len(groups)))
size = np.array([sum(r["group"] == g for r in rows) for g in groups])
for a, b in ("DB", "EB", "ED"):
    gain = np.array([sum(r[a] - r[b] for r in rows if r["group"] == g) for g in groups])
    low, high = np.percentile(gain[pick].sum(1) / size[pick].sum(1), [2.5, 97.5])
    print(f"{a} minus {b}: {gain.sum() / size.sum():+.2f} (95% range {low:+.2f} to {high:+.2f})")
