"""Step one for every report the judges need: new reports whose match is in the top 10, and their candidates.

DEVELOPMENT cases only. Usage: uv run scripts/read_reports.py [max_reports] [extra]
With "extra" it asks the new level 2 questions instead of the first six.
Safe to stop: finished reports are saved and skipped next time.
"""
import json
import sys
import time
from pathlib import Path

from samecause.data import load_reports
from samecause.discover import EXTRA_ASK, extra_form
from samecause.percept import FACTS, check, clean, fill, read

ROOT = Path(__file__).parents[1]
reports = load_reports(ROOT / "data/raw/vscode_2021q1")
cases = json.loads((ROOT / "data/interim/baseline_dev.json").read_text())
judged = [c for c in cases if set(c["answers"]) & set(c["B meaning"][:10])]
need = list(dict.fromkeys(n for c in judged for n in [c["query"], *c["B meaning"][:10]]))
print(len(judged), "cases,", len(need), "reports", flush=True)
args = sys.argv[1:]
kinds = ("extra",) if "extra" in args else ("plain", "lenses")
limit = next((int(a) for a in args if a.isdigit()), len(need))
start, failed = time.time(), []
for i, n in enumerate(need[:limit], 1):
    for kind in kinds:
        try:
            t = time.time()
            cache = ROOT / "data/cache/percept"
            raw = fill(EXTRA_ASK, extra_form(), reports[n], cache) if kind == "extra" else read(kind, reports[n], cache)
        except (OSError, ValueError) as error:
            failed.append((n, kind, str(error)))
            continue
        if limit < 20:
            print(n, kind, f"{time.time() - t:.1f}s", json.dumps(raw))
            if kind == "lenses":
                kept = check(raw, clean(reports[n]))
                print("   dropped:", [f for f in FACTS if raw[f] and not kept[f]])
    if i % 25 == 0:
        print(i, f"{time.time() - start:.0f}s", flush=True)
print("done", f"{time.time() - start:.0f}s", "failed:", failed)
