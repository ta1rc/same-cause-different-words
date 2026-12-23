"""Score search on the 113 practice cases. The locked causes are never loaded.

Usage: uv run --group train scripts/eval_search.py NAME [WEIGHTS]   score one model and save where each match landed
       uv run --group train scripts/eval_search.py --gate           rerun the published model; fail if it got worse
"""
import json
import sys
from pathlib import Path

import numpy as np

from samecause.data import load_reports
from samecause.results import hits, interval, regressions
from samecause.search import ROOT, WEIGHTS, Search

ALLOWED_DROP = 0.02  # of all cases, about two reports


def run(weights: Path | None) -> tuple[list[dict], list[list[int]], list[int | None]]:
    cases = json.loads((ROOT / "data/interim/baseline_dev.json").read_text())
    search = Search(load_reports(ROOT / "data/raw/vscode_2021q1"), weights)
    found = search.before([c["query"] for c in cases])
    ranked = [found[c["query"]] for c in cases]
    return cases, ranked, [next((i for i, n in enumerate(r, 1) if n in c["answers"]), None) for c, r in zip(cases, ranked)]


def gate() -> int:
    saved = next(s for s in json.loads((ROOT / "evals/results.json").read_text())["systems"] if s["id"] == "tuned")["place"]
    cases, _, place = run(WEIGHTS)
    failed = False
    for k in (1, 10):
        lost, gained = regressions(saved, place, k)
        was, now = hits(saved, k).mean(), hits(place, k).mean()
        bad = was - now > ALLOWED_DROP
        failed |= bad
        print(f"top {k:2}: {was:.3f} -> {now:.3f}  {'FAIL' if bad else 'ok'}"
              + (f"  lost {[cases[i]['query'] for i in lost]}" if lost else "") + (f"  gained {[cases[i]['query'] for i in gained]}" if gained else ""))
    return int(failed)


if __name__ == "__main__":
    if sys.argv[1:] == ["--gate"]:
        raise SystemExit(gate())
    cases, ranked, place = run(Path(sys.argv[2]) if len(sys.argv) > 2 else None)
    (ROOT / f"data/interim/search_{sys.argv[1]}.json").write_text(json.dumps({"ranked": ranked, "place": place}))
    base = [next((i for i, n in enumerate(c["B meaning"], 1) if n in c["answers"]), None) for c in cases]
    low = np.array([c["overlap"] < .2 for c in cases])
    for k in (1, 10, 50):
        new, old = hits(place, k), hits(base, k)
        d, a, b = interval(new, old, [c["group"] for c in cases])
        lost, gained = regressions(base, place, k)
        print(f"top {k:2}: {new.mean():.3f}, was {old.mean():.3f}, change {d:+.3f} (95% {a:+.3f} to {b:+.3f}) | "
              f"few shared words {new[low].mean():.3f} (was {old[low].mean():.3f}), more {new[~low].mean():.3f} (was {old[~low].mean():.3f}) | recovered {len(gained)}, lost {len(lost)}")
