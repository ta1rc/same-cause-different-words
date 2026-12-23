"""Systems A (keywords), B (meaning) and C (both), on DEVELOPMENT cases only. Usage: uv run scripts/run_baseline.py"""
import json
import time
from pathlib import Path

import numpy as np

from samecause.bm25 import BM25, tokenize
from samecause.cases import development_cases, time_order
from samecause.data import load_links, load_reports
from samecause.embed import embed_cached, fuse, nearest
from samecause.evaluate import by_group, mean, recall_at_k

ROOT = Path(__file__).parents[1]
reports = load_reports(ROOT / "data/raw/vscode_2021q1")
people, bot, split = development_cases(reports, load_links(ROOT / "data/interim/links.csv"))
order = time_order(reports)
wanted = {c.query for c in people + bot}
sides = list(split.values())
print(f"{len(reports)} reports | causes: {sides.count('dev')} dev, {sides.count('test')} test (locked)")

index, keywords = BM25(), {}
for n in order:
    tokens = tokenize(f"{reports[n].title} {reports[n].body}")
    if n in wanted:
        keywords[n] = [d for d, _ in index.search(tokens, 50)]
    index.add(n, tokens)

start = time.time()
text = {n: f"{reports[n].title}\n{reports[n].body}" for n in order}
documents = embed_cached(["search_document: " + text[n] for n in order], ROOT / "data/cache/embeddings")
asked = sorted(wanted)
queries = dict(zip(asked, embed_cached(["search_query: " + text[n] for n in asked], ROOT / "data/cache/embeddings")))
print(f"vectors ready in {time.time() - start:.0f}s")
meaning = {}
for i, n in enumerate(order):
    if n in wanted:
        meaning[n] = [order[j] for j in nearest(queries[n], documents[:i], 50)]
systems = {"A keywords": keywords, "B meaning": meaning, "C both": {n: fuse([keywords[n], meaning[n]]) for n in wanted}}

rows = [("people's links: all", people), ("  titles share 0 words", [c for c in people if c.overlap == 0]),
        ("  overlap under 0.2", [c for c in people if 0 < c.overlap < .2]),
        ("  overlap 0.2 and up", [c for c in people if c.overlap >= .2]), ("bot-only links", bot)]
for name, ranked in systems.items():
    print(f"\n{name:26}cases   R@1  R@10  R@50  R@10 by cause")
    for label, cases in rows:
        hits = {k: [recall_at_k(ranked[c.query], c.answers, k) for c in cases] for k in (1, 10, 50)}
        print(f"  {label:24}{len(cases):5}" + "".join(f"{mean(hits[k]):6.2f}" for k in hits) + f"{by_group(cases, hits[10]):10.2f}")


def compare(better, base, cases, rounds=5000):
    """Resample whole causes, because reports about one incident are not independent."""
    groups = {}
    for c in cases:
        gain = recall_at_k(systems[better][c.query], c.answers, 10) - recall_at_k(systems[base][c.query], c.answers, 10)
        groups.setdefault(c.group, []).append(gain)
    total = np.array([sum(v) for v in groups.values()]); size = np.array([len(v) for v in groups.values()])
    pick = np.random.default_rng(0).integers(0, len(total), (rounds, len(total)))
    low, high = np.percentile(total[pick].sum(1) / size[pick].sum(1), [2.5, 97.5])
    print(f"  {better} minus {base}: {total.sum() / size.sum():+.2f}  (95% range {low:+.2f} to {high:+.2f})")


for label, cases in (("all", people), ("overlap below 0.2, including 0", [c for c in people if c.overlap < .2])):
    print(f"\ntop-10 difference, {label}")
    compare("B meaning", "A keywords", cases); compare("C both", "A keywords", cases); compare("C both", "B meaning", cases)
(ROOT / "data/interim/baseline_dev.json").write_text(json.dumps([
    {"query": c.query, "answers": sorted(c.answers), "group": c.group, "overlap": round(c.overlap, 3),
     **{name: ranked[c.query] for name, ranked in systems.items()}} for c in people]))
