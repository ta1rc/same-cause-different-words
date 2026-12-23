"""Blind test of a stronger judge on DEVELOPMENT cases. Rules are in DESIGN.md, written before any result.

Usage: uv run scripts/blind_claude.py make FOLDER    writes case files; the key goes to data/interim
       uv run scripts/blind_claude.py score FOLDER   reads the answers and scores them
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

from samecause.data import load_reports
from samecause.percept import clean, read

ROOT = Path(__file__).parents[1]
KEY = ROOT / "data/interim/blind_key.json"
BATCHES = {"F": 8, "G": 2}
cases = json.loads((ROOT / "data/interim/baseline_dev.json").read_text())


def hide(text: str) -> str:
    """Remove issue numbers and links, which could point straight at the answer."""
    text = re.sub(r"https?://\S+", "[link]", text)
    return re.sub(r"(?:[\w-]+/[\w-]+)?#\d{2,}", "[issue]", text)


def make(folder: Path) -> None:
    reports = load_reports(ROOT / "data/raw/vscode_2021q1")
    judged = [c for c in cases if set(c["answers"]) & set(c["B meaning"][:10])]
    key = {}
    for arm, count in BATCHES.items():
        rng = np.random.default_rng([7, ord(arm)])
        # Sorting by cause and dealing round-robin spreads each incident over the helpers.
        order = sorted(rng.permutation(len(judged)).tolist(), key=lambda i: judged[i]["group"])
        batches = [order[b::count] for b in range(count)]
        for b, batch in enumerate(batches, 1):
            parts = []
            for i in rng.permutation(batch).tolist():
                name = f"{arm}{rng.integers(10**5, 10**6)}"
                shown = rng.permutation(judged[i]["B meaning"][:10]).tolist()
                key[name] = {"arm": arm, "batch": b, "query": judged[i]["query"], "shown": shown}

                def show(n: int) -> str:
                    r = reports[n]
                    if arm == "F":
                        return hide(clean(r))
                    return hide(read("plain", r, ROOT / "data/cache/percept", None)["summary"])
                parts.append(f"######## CASE {name} ########\n=== NEW ===\n{show(judged[i]['query'])}\n\n" + "\n\n".join(
                    f"=== c{k} ===\n{show(n)}" for k, n in enumerate(shown, 1)))
            (folder / f"{arm}{b}.txt").write_text("\n\n\n".join(parts))
    if len(key) != 2 * len(judged):
        raise SystemExit("two cases drew the same name; change the seed")
    KEY.write_text(json.dumps(key))
    print(len(key), "cases written")


def score(folder: Path) -> None:
    key = json.loads(KEY.read_text())
    got = {}
    for f in sorted(folder.glob("*.answers.json")):
        for a in json.loads(f.read_text()):
            if a["case"] in got or a["case"] not in key:
                raise SystemExit(f"repeated or unknown case {a['case']} in {f.name}")
            got[a["case"]] = a
    if missing := set(key) - set(got):
        raise SystemExit(f"no answer for {sorted(missing)}")
    where = {c["query"]: i for i, c in enumerate(cases)}
    old = json.loads((ROOT / "data/interim/learned_dev.json").read_text())
    if old["queries"] != [c["query"] for c in cases]:
        raise SystemExit("case order differs from learned_dev.json")
    result = {k: np.array(old["result"][k]) for k in ("search", "control, learned", "control, equal")}
    sure = {}
    for arm in BATCHES:
        result[arm], sure[arm] = np.zeros(len(cases)), []
        for name, k in key.items():
            if k["arm"] == arm:
                i = where[k["query"]]
                result[arm][i] = k["shown"][int(got[name]["pick"][1:]) - 1] in cases[i]["answers"]
                sure[arm].append((got[name]["sure"], result[arm][i]))
    overlap, group = np.array([c["overlap"] for c in cases]), np.array([c["group"] for c in cases])
    groups = np.unique(group)
    size = np.array([(group == g).sum() for g in groups])
    print("first place            all  below .2  .2 and up  by cause")
    for name, v in result.items():
        print(f"{name:18}{v.mean():8.3f}{v[overlap < .2].mean():10.2f}{v[overlap >= .2].mean():11.2f}"
              f"{np.mean([v[group == g].mean() for g in groups]):10.2f}   {int(v.sum())}/{len(v)}")
    pick = np.random.default_rng(0).integers(0, len(groups), (5000, len(groups)))
    for a, b in (("F", "control, learned"), ("G", "control, learned"), ("F", "G"), ("F", "search")):
        gain = np.array([(result[a] - result[b])[group == g].sum() for g in groups])
        low, high = np.percentile(gain[pick].sum(1) / size[pick].sum(1), [2.5, 97.5])
        print(f"{a} minus {b}: {gain.sum() / size.sum():+.3f} (95% range {low:+.3f} to {high:+.3f})")
    for arm, pairs in sure.items():
        for low, high in ((0, 50), (50, 80), (80, 101)):
            hit = [h for s, h in pairs if low <= s < high]
            print(f"{arm} sure {low}-{high - 1}: {len(hit)} cases, {np.mean(hit) if hit else float('nan'):.2f} right")
    (ROOT / "data/interim/blind_dev.json").write_text(json.dumps(
        {"queries": [c["query"] for c in cases], "result": {a: result[a].tolist() for a in BATCHES}, "answers": got}))


if __name__ == "__main__":
    {"make": make, "score": score}[sys.argv[1]](Path(sys.argv[2]))
