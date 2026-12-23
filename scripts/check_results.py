"""Recalculate the published table from evals/results.json. Fails when the README differs or a score falls below its floor.

Usage: uv run scripts/check_results.py           check (runs on every push)
       uv run scripts/check_results.py --write   put the recalculated table in the README
"""
import json
import sys
from pathlib import Path

from samecause.results import hits, interval, replace_block, table

ROOT = Path(__file__).parents[1]
saved = json.loads((ROOT / "evals/results.json").read_text())
floors = json.loads((ROOT / "evals/floors.json").read_text())
place = {s["id"]: s["place"] for s in saved["systems"]}
problems = [f"{name} covers {len(p)} of {len(saved['cases'])} cases" for name, p in place.items() if len(p) != len(saved["cases"])]
problems += [f"{name} top {k} is {hits(place[name], int(k)).mean():.3f}, below {floor}"
             for name, limits in floors.items() for k, floor in limits.items() if hits(place[name], int(k)).mean() < floor]

readme = ROOT / "README.md"
text = readme.read_text()
wanted = replace_block(text, table(saved))
if "--write" in sys.argv:
    readme.write_text(wanted)
elif wanted != text:
    problems.append("the README table does not match evals/results.json; run scripts/check_results.py --write")

cause = [c["cause"] for c in saved["cases"]]
for a, b, k in (("tuned", "meaning", 10), ("tuned", "meaning", 1), ("tuned_summary", "tuned", 1), ("summary", "meaning", 1), ("lenses", "summary", 1), ("claude_full", "summary", 1)):
    if a in place:
        print(f"{a} minus {b}, top {k}: " + "%+.3f (95%% %+.3f to %+.3f)" % interval(hits(place[a], k), hits(place[b], k), cause))
print("\n".join(f"PROBLEM: {p}" for p in problems) or f"ok: {len(place)} systems, {len(saved['cases'])} cases")
raise SystemExit(bool(problems))
