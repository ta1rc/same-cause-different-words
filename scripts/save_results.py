"""Collect per-case results into evals/results.json, the one source for every published number.

It holds issue numbers and places only, no issue text. Usage: uv run scripts/save_results.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).parents[1]
DATA = ROOT / "data/interim"
cases = json.loads((DATA / "baseline_dev.json").read_text())
judge = json.loads((DATA / "learned_dev.json").read_text())
blind = json.loads((DATA / "blind_dev.json").read_text())
asked = [c["query"] for c in cases]
assert asked == judge["queries"] == blind["queries"], "the result files cover different cases"


def place(ranked) -> list:
    return [next((i for i, n in enumerate(r, 1) if n in c["answers"]), None) for r, c in zip(ranked, cases, strict=True)]


def judged(first: list[float], searched: list) -> list:
    """A judge only reorders search's top 10. 2 stands for "in the top 10 but not chosen"."""
    return [1 if hit else 2 if at and at <= 10 else None for hit, at in zip(first, searched, strict=True)]


meaning = place([c["B meaning"] for c in cases])
systems = [{"id": "keywords", "name": "Keyword search (BM25)", "place": place([c["A keywords"] for c in cases])},
           {"id": "meaning", "name": "Search by meaning (embeddings)", "place": meaning}]
tuned = DATA / "search_tuned.json"
if tuned.exists():
    systems.append({"id": "tuned", "name": "Search by meaning, trained on past duplicates", "best": True, "place": json.loads(tuned.read_text())["place"]})
systems += [{"id": "lenses", "name": "Six lenses, local 7B model", "place": judged(judge["result"]["all lenses, learned"], meaning)},
            {"id": "summary", "name": "One-sentence summary, local 7B model", "place": judged(judge["result"]["control, learned"], meaning)},
            {"id": "claude_summaries", "name": "Claude, reading the same summaries", "place": judged(blind["result"]["G"], meaning)},
            {"id": "claude_full", "name": "Claude, reading the full reports", "place": judged(blind["result"]["F"], meaning)}]
extra = DATA / "rerank_tuned.json"
if extra.exists():
    r = json.loads(extra.read_text())
    systems.append({"id": "tuned_summary", "name": "Trained search, then one-sentence summary, local 7B model", "place": judged(r["first"], json.loads(tuned.read_text())["place"])})
(ROOT / "evals/results.json").write_text(json.dumps(
    {"about": "Development cases. place = where the first true match landed, null = not in the top 50. For judges, 2 = in the top 10 but not chosen.",
     "cases": [{"query": c["query"], "answers": sorted(c["answers"]), "cause": c["group"], "title_overlap": c["overlap"]} for c in cases],
     "systems": systems}, indent=None, separators=(",", ":")) + "\n")
print(len(cases), "cases,", [s["id"] for s in systems])
