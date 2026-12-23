"""Pick the true match from a short list. Two judges see the same reports in the same order:

  plain   summarise the new report, then score each candidate once (the control)
  lenses  say what happened and under what conditions, then score each candidate on both (the idea)

The model only gives scores. Code adds them up, and ties keep the order from search by meaning.
"""
import hashlib
import json
import random
import urllib.request
from pathlib import Path

from .data import Report

MODEL = "qwen2.5:7b-instruct-q4_K_M"
CHARS = 600

PLAIN = """Decide which earlier reports describe the same underlying problem as the NEW report.
First write a one-sentence summary of the NEW report. Then give every candidate a list with one score:
0 = clearly a different problem, 6 = clearly the same problem."""

LENSES = """Decide which earlier reports have the same underlying cause as the NEW report, using two questions.
First, for the NEW report, write "happened": what actually went wrong, ignoring what the person wanted,
and "conditions": the version, system, action or change that goes with it, and when it does not happen.
Use only what the report says. Then give every candidate a list with two scores, [happened, conditions]:
happened: 0 = something different went wrong, 3 = the same thing went wrong.
conditions: 0 = the conditions conflict, 1 = not enough said, 3 = the same conditions."""


def schema(kind: str, count: int) -> dict:
    text = {"type": "string", "maxLength": 300}
    first, scores, top = ({"summary": text}, 1, 6) if kind == "plain" else ({"happened": text, "conditions": text}, 2, 3)
    # Bare number lists: long labels made up most of what the model had to write.
    one = {"type": "array", "items": {"type": "integer", "minimum": 0, "maximum": top}, "minItems": scores, "maxItems": scores}
    parts = first | {f"c{i}": one for i in range(1, count + 1)}
    return {"type": "object", "properties": parts, "required": list(parts)}


def shuffled(query: int, candidates: list[int]) -> list[int]:
    """Hide the search order, so a judge cannot score well by always choosing the first."""
    return random.Random(query).sample(candidates, len(candidates))


def prompt(kind: str, new: Report, shown: list[Report]) -> str:
    def show(r: Report) -> str:
        return f"{r.title}\n{r.body[:CHARS]}"
    listed = "\n\n".join(f"--- c{i} ---\n{show(r)}" for i, r in enumerate(shown, 1))
    return f"--- NEW ---\n{show(new)}\n\n{listed}\n\n--- TASK ---\n{PLAIN if kind == 'plain' else LENSES}"


def ask(text: str, form: dict) -> dict:
    body = {"model": MODEL, "stream": False, "format": form, "messages": [{"role": "user", "content": text}],
            "options": {"temperature": 0, "seed": 0, "num_ctx": 8192, "num_predict": 900}}
    request = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.loads(json.load(response)["message"]["content"])


def judge(kind: str, new: Report, candidates: list[Report], cache: Path, asker=ask) -> tuple[list[int], dict] | None:
    """Returns candidate numbers, best first, and the model's raw answer. With asker=None, only looks in the cache."""
    by_number = {r.number: r for r in candidates}
    shown = shuffled(new.number, list(by_number))
    text, form = prompt(kind, new, [by_number[n] for n in shown]), schema(kind, len(shown))
    file = cache / (hashlib.sha256(json.dumps([MODEL, text, form]).encode()).hexdigest()[:24] + ".json")
    if file.exists():
        answer = json.loads(file.read_text())
    elif asker is None:
        return None
    else:
        answer = asker(text, form)
        cache.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(answer))
    total = {n: sum(answer[f"c{i}"]) for i, n in enumerate(shown, 1)}
    return sorted(by_number, key=lambda n: -total[n]), answer  # stable sort: ties keep search order


def scores(query: int, candidates: list[int], answer: dict) -> dict[int, list[int]]:
    return {n: answer[f"c{i}"] for i, n in enumerate(shuffled(query, candidates), 1)}
