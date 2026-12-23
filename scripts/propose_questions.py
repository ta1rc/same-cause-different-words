"""Ask the model what question would have fixed each search mistake. Uses only the 'propose' half of the practice causes."""
import json
import time
from pathlib import Path

from samecause.data import load_reports
from samecause.discover import halves, mistake
from samecause.judge import ask

ROOT = Path(__file__).parents[1]
reports = load_reports(ROOT / "data/raw/vscode_2021q1")
cases = json.loads((ROOT / "data/interim/baseline_dev.json").read_text())
judged = [c for c in cases if set(c["answers"]) & set(c["B meaning"][:10])]
propose, _ = halves([c["group"] for c in judged])
found, seen, start = [], set(), time.time()
for c in judged:
    top = c["B meaning"][:10]
    if c["group"] not in propose or c["group"] in seen or top[0] in c["answers"]:
        continue
    seen.add(c["group"])  # one mistake per cause
    right = next(n for n in top if n in c["answers"])
    answer = ask(*mistake(reports[c["query"]], reports[right], reports[top[0]]))
    found.append({"new": c["query"], "right": right, "wrong": top[0], **answer})
    print(f"{time.time() - start:.0f}s #{c['query']}: {answer['question']}\n     {answer['new_answer'][:70]} | {answer['right_answer'][:70]} | {answer['wrong_answer'][:70]}", flush=True)
(ROOT / "data/interim/proposed_questions.json").write_text(json.dumps(found, indent=1, ensure_ascii=False))
