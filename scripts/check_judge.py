"""Did the judge describe the NEW report, or mix it up with a candidate? DEVELOPMENT cases only.

A description counts as mixed up when it is closer in meaning to a candidate than to the NEW report.
Close duplicates can trigger this honestly, so true matches are left out of the comparison.
"""
import json
from pathlib import Path

import numpy as np

from samecause.data import load_reports
from samecause.embed import embed
from samecause.judge import CHARS

ROOT = Path(__file__).parents[1]
reports = load_reports(ROOT / "data/raw/vscode_2021q1")
answers = {c["query"]: set(c["answers"]) for c in json.loads((ROOT / "data/interim/baseline_dev.json").read_text())}
rows = [r for r in json.loads((ROOT / "data/interim/judge_dev.json").read_text()) if "E_raw" in r]


def unit(texts):
    v = np.array(embed(texts), dtype=float)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def doc(n):
    return f"search_document: {reports[n].title}\n{reports[n].body[:CHARS]}"


mixed = {"D": [], "E": []}
for r in rows:
    others = [n for n in r["E_order"] if n not in answers[r["query"]]]
    said = unit(["search_document: " + r["D_raw"]["summary"], "search_document: " + r["E_raw"]["happened"]])
    docs = unit([doc(n) for n in [r["query"], *others]])
    for k, v in zip("DE", said):
        s = docs @ v
        if s[0] < s[1:].max():
            mixed[k].append((float(s[1:].max() - s[0]), r["query"], others[int(s[1:].argmax())]))
for k, name in (("D", "plain"), ("E", "lenses")):
    bad = {q for _, q, _ in mixed[k]}
    good = [r for r in rows if r["query"] not in bad]
    print(f"{name}: described another report in {len(bad)} of {len(rows)}")
    for label, s in (("  mixed up", [r for r in rows if r["query"] in bad]), ("  described correctly", good)):
        if s:
            print(f"{label:24}{len(s):4} cases  B {np.mean([r['B'] for r in s]):.2f}  {k} {np.mean([r[k] for r in s]):.2f}")
    for gap, q, n in sorted(mixed[k], reverse=True)[:5]:
        r = next(r for r in rows if r["query"] == q)
        print(f"    {gap:.2f} NEW: {reports[q].title[:60]!r} | SAID: {(r['D_raw']['summary'] if k == 'D' else r['E_raw']['happened'])[:90]!r}")
both = {q for _, q, _ in mixed["D"]} | {q for _, q, _ in mixed["E"]}
s = [r for r in rows if r["query"] not in both]
print(f"both described correctly: {len(s)} cases  " + "  ".join(f"{k} {np.mean([r[k] for r in s]):.2f}" for k in "BDE"))
for k in "DE":
    tops = [sorted((sum(v) for c, v in r[k + "_raw"].items() if c[0] == "c" and c[1:].isdigit()), reverse=True) for r in rows]
    print(f"{k}: top score tied in {sum(t[0] == t[1] for t in tops if len(t) > 1)} of {len(rows)}; everything scored 0 in {sum(t[0] == 0 for t in tops)}")
flips = {k: (sum(r[k] > r["B"] for r in rows), sum(r[k] < r["B"] for r in rows)) for k in "DE"}
print("fixed / broke compared with search:", flips)
