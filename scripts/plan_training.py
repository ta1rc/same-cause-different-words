"""Show what the search model may learn from, and prove nothing leaks.

Usage: uv run scripts/plan_training.py [--history]   (--history adds 2018 and 2019)
"""
import collections
import json
import sys
from pathlib import Path

from samecause.data import cause_groups, load_links, load_reports, HUMAN
from samecause.training import batches, plan

ROOT = Path(__file__).parents[1]


def load_issues(folder: Path) -> dict[int, dict]:
    return {i["number"]: i for f in sorted(folder.glob("*.json")) for i in json.loads(f.read_text())["issues"]}


def folders(history: bool) -> list[Path]:
    return [ROOT / f"data/raw/{name}" for name in (["vscode_2018_2019"] if history else []) + ["vscode_2020"]]


def load(history: bool = False) -> tuple:
    reports, issues = {}, {}
    for folder in folders(history):
        reports |= load_reports(folder, "2018-01-01" if history else "2020-01-01", "2021-01-01")
        issues |= load_issues(folder)
    issues = {n: i for n, i in issues.items() if n in reports}
    return reports, plan(reports, issues, load_issues(ROOT / "data/raw/vscode_2021q1"))


if __name__ == "__main__":
    history = "--history" in sys.argv
    numbers = set()
    for f in (f for folder in folders(history) for f in folder.glob("*.json")):
        o = json.loads(f.read_text())
        numbers |= {i["number"] for i in o["issues"]} | set(o["absent"])
    print(f"numbers {min(numbers)} to {max(numbers)}, gaps: {max(numbers) - min(numbers) + 1 - len(numbers)}")
    reports, p = load(history)
    print(f"{len(reports)} reports,", dict(sorted(collections.Counter(r.created[:4 if history else 7] for r in reports.values()).items())))
    sizes = sorted((len(m) for m in p.train.values()), reverse=True)
    print(f"train: {len(p.train)} causes, {sum(sizes)} reports, largest {sizes[:6]}; dropped for touching 2021: {p.dropped}")
    print(f"validate: {len(p.validate)} cases from {len({c.group for c in p.validate})} causes")
    one = batches(p.train, 32, 0)
    print(f"one pass: {sum(map(len, one))} pairs in {len(one)} batches")
    used = {n for m in p.train.values() for n in m}
    pool = load_reports(ROOT / "data/raw/vscode_2021q1")
    assert not used & set(pool) and not used & {n for c in p.validate for n in (c.query, *c.answers)}
    assert max(reports[n].created for n in used) < "2020-10-01"
    assert min(reports[n].created for c in p.validate for n in (c.query, *c.answers)) >= "2020-10-01"
    print("no training report appears in validation, practice or locked data")
