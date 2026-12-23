"""The whole pipeline on the practice cases: trained search finds ten, then the summary step reorders them.

Same clues, prompts and learning rule as the summary control in run_learned.py. Only the ten candidates and the
search clue change. Usage: uv run --group train scripts/rerank_tuned.py   (needs Ollama; answers are saved, so it can resume)
"""
import json
import time

import numpy as np

from samecause.compare import compare, note
from samecause.data import load_reports
from samecause.embed import embed_cached
from samecause.learn import held_out, scale
from samecause.percept import read
from samecause.results import interval
from samecause.search import ROOT, WEIGHTS, Search

CACHE = ROOT / "data/cache"
reports = load_reports(ROOT / "data/raw/vscode_2021q1")
cases = json.loads((ROOT / "data/interim/baseline_dev.json").read_text())
tens = [r[:10] for r in json.loads((ROOT / "data/interim/search_tuned.json").read_text())["ranked"]]
judged = [(c, ten) for c, ten in zip(cases, tens, strict=True) if set(c["answers"]) & set(ten)]
need = list(dict.fromkeys(n for c, ten in judged for n in [c["query"], *ten]))
start, summary = time.time(), {}
for i, n in enumerate(need, 1):
    summary[n] = read("plain", reports[n], CACHE / "percept")
    if i % 50 == 0:
        print(f"read {i} of {len(need)}, {time.time() - start:.0f}s", flush=True)
notes = {n: note("plain", summary[n]) for n in need}
like = {s: dict(zip(need, embed_cached([f"search_{s}: {summary[n]['summary']}" for n in need], CACHE / "embeddings"))) for s in ("query", "document")}
asked = {}
for i, (c, ten) in enumerate(judged, 1):
    asked[c["query"]] = compare("plain", c["query"], ten, notes, CACHE / "compare")
    if i % 20 == 0:
        print(f"compared {i} of {len(judged)}, {time.time() - start:.0f}s", flush=True)

search = Search(reports, WEIGHTS)  # last, so two models are never in memory for long
from samecause.search import saved_vectors  # noqa: E402
queries = [c["query"] for c in cases]
vector = dict(zip(queries, saved_vectors(search.encoder, [search.text(reports[n]) for n in queries], "query", search.name, search.cache)))
data, hits = [], []
for c, ten in judged:
    q = c["query"]
    clues = [[vector[q] @ search.vectors[search.place[n]], like["query"][q] @ like["document"][n], asked[q][n]] for n in ten]
    hits.append(np.array([n in c["answers"] for n in ten]))
    data.append((scale(np.array(clues, float)), hits[-1]))
scores = held_out(data, [c["group"] for c, _ in judged])
right = {c["query"]: float(h[int(np.argmax(s))]) for (c, _), h, s in zip(judged, hits, scores)}
first = [right.get(q, 0.0) for q in queries]
old = json.loads((ROOT / "data/interim/learned_dev.json").read_text())["result"]
print(f"right match first: {np.mean(first):.3f}")
for name, other in (("the summary step on the old search", old["control, learned"]), ("the old search alone", old["search"])):
    print(f"  minus {name} ({np.mean(other):.3f}): " + "%+.3f (95%% %+.3f to %+.3f)" % interval(np.array(first), np.array(other), [c["group"] for c in cases]))
(ROOT / "data/interim/rerank_tuned.json").write_text(json.dumps({"first": first}))
