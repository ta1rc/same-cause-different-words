"""Load reports and duplicate links, and split them so the test cases stay unseen."""
import csv
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

START, END = "2021-01-01", "2021-04-01"
HUMAN = {"staff", "user"}
# Pairs discussed while designing the system. Their whole groups can never be test cases.
SEEN = {115784, 116126}


@dataclass(frozen=True)
class Report:
    number: int
    title: str
    body: str
    created: str


@dataclass(frozen=True)
class Link:
    older: int
    newer: int
    evidence: str
    overlap: float


def clean(body: str) -> str:
    """Drop template comments, collapsed machine details and image addresses. Keep what the person wrote."""
    body = re.sub(r"<!--.*?-->", " ", body or "", flags=re.S)
    body = re.sub(r"<details>.*?(</details>|\Z)", " ", body, flags=re.S | re.I)
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)|<img[^>]*>", " ", body)
    body = re.sub(r"Does this issue occur when all extensions are disabled\?:?", " ", body)
    return re.sub(r"[ \t]+", " ", body).strip()


def load_reports(folder: Path, start: str = START, end: str = END) -> dict[int, Report]:
    """Comments are never loaded: they contain the answers."""
    out = {}
    for f in sorted(folder.glob("*.json")):
        for i in json.loads(f.read_text())["issues"]:
            if start <= i["createdAt"][:10] < end:
                out[i["number"]] = Report(i["number"], i["title"], clean(i["body"]), i["createdAt"])
    if not out:
        raise FileNotFoundError(f"no reports in {folder}; run scripts/fetch_issues.py first")
    return out


def load_links(path: Path) -> list[Link]:
    with path.open() as f:
        return [Link(int(r["older"]), int(r["newer"]), r["evidence"], float(r["title_overlap"]))
                for r in csv.DictReader(f)]


def cause_groups(links: list[Link]) -> dict[int, int]:
    """Map each report to its group's smallest number. A~B and B~C puts A, B and C together."""
    parent: dict[int, int] = {}

    def find(x: int) -> int:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for link in links:
        a, b = find(link.older), find(link.newer)
        parent[max(a, b)] = min(a, b)
    return {x: find(x) for x in list(parent)}


def split_groups(group_of: dict[int, int], dev_share: float = 0.3) -> dict[int, str]:
    """Give each group 'dev' or 'test' by hashing its id: stable, and one incident never sits on both sides."""
    seen = {group_of[n] for n in SEEN if n in group_of}
    return {g: "dev" if g in seen or int(hashlib.sha256(f"samecause-v1:{g}".encode()).hexdigest(), 16) % 1000
            < dev_share * 1000 else "test" for g in set(group_of.values())}
