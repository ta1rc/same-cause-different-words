"""Pick 30 practice pairs for a person to judge without seeing the labels. Usage: uv run scripts/pick_pairs.py

12 confirmed matches and 18 lookalikes (close in meaning, not labelled a match), one per new complaint, shuffled.
The key goes to its own file, so the judging page never sends it.
"""
import json
import random
from pathlib import Path

from samecause.data import load_reports

ROOT = Path(__file__).parents[1]
SEEN = {114274, 114192, 114578, 113180, 116126}  # already discussed
out, key = ROOT / "data/interim/audit_pairs.json", ROOT / "data/interim/audit_key.json"
if out.exists():
    raise SystemExit("Pairs already picked; delete the file by hand to pick again.")

reports = load_reports(ROOT / "data/raw/vscode_2021q1")
cases = json.loads((ROOT / "data/interim/baseline_dev.json").read_text())
rng = random.Random(30)
rng.shuffle(cases)


def usable(*numbers):
    return not SEEN & set(numbers) and all(80 <= len(reports[n].body) <= 3000 for n in numbers)


pairs, used = [], set()
for label, want in (("match", 12), ("lookalike", 18)):
    for c in cases:
        if want == 0:
            break
        pool = c["answers"] if label == "match" else [n for n in c["B meaning"][:5] if n not in c["answers"]]
        pool = [n for n in pool if n not in used and usable(c["query"], n)]
        if c["query"] in used or not pool:
            continue
        other = rng.choice(pool)
        pairs.append({"new": c["query"], "old": other, "label": label})
        used |= {c["query"], other}
        want -= 1
rng.shuffle(pairs)
out.write_text(json.dumps([{"id": i, "new": p["new"], "old": p["old"]} for i, p in enumerate(pairs, 1)], indent=1))
key.write_text(json.dumps({i: p["label"] for i, p in enumerate(pairs, 1)}))
print(len(pairs), "pairs saved")
