"""Time each stage for one new report, on this machine. Usage: uv run --group train scripts/speed.py

The first call of each kind is left out, because it includes loading. Saved answers are bypassed.
"""
import json
import statistics
import time

import numpy as np

from samecause.compare import compare, note
from samecause.data import load_reports
from samecause.embed import nearest
from samecause.percept import read
from samecause.search import ROOT, WEIGHTS, Search


def timed(work, rounds: list) -> float:
    took = []
    for item in rounds:
        start = time.perf_counter()
        work(item)
        took.append(time.perf_counter() - start)
    return statistics.median(took[1:])


reports = load_reports(ROOT / "data/raw/vscode_2021q1")
numbers = [int(n) for n in np.random.default_rng(0).choice(sorted(reports), 12, replace=False)]
search = Search(reports, WEIGHTS if WEIGHTS.exists() else None)
texts = [search.text(reports[n]) for n in numbers]
out = {"turn a report into a vector": timed(lambda t: search.encoder.read([t], "query"), texts),
       "compare it with 5,740 vectors": timed(lambda i: nearest(search.vectors[i], search.vectors, 10), list(range(200)))}
found = {n: [r.number for r, _ in search.find(search.text(reports[n]), 11) if r.number != n][:10] for n in numbers[:6]}
del search  # free the graphics memory before the language model loads


class Empty:
    """A cache that never has the answer and never keeps one."""
    def __truediv__(self, name): return self
    def exists(self): return False
    def mkdir(self, **_): pass
    def write_text(self, _): pass


summary = {}
out["summarise a report (7B model)"] = timed(lambda n: summary.update({n: read("plain", reports[n], Empty())}), numbers[:8])
for ten in found.values():
    for n in ten:
        summary.setdefault(n, None)
cached = {n: read("plain", reports[n], ROOT / "data/cache/percept") if s is None else s for n, s in summary.items()}
notes = {n: note("plain", s) for n, s in cached.items()}
out["score ten candidates (7B model)"] = timed(lambda n: compare("plain", n, found[n], notes, Empty()), list(found))
for name, seconds in out.items():
    print(f"{name:36}{seconds * 1000:9.1f} ms")
(ROOT / "data/interim/speed.json").write_text(json.dumps(out))
