"""Step two: compare finished notes. The model never sees the original reports here, only what step one wrote."""
import hashlib
import json
from pathlib import Path

from .judge import MODEL, ask, shuffled

TASKS = {
    "plain": "Each entry is a summary of a bug report. Score how likely each one describes the same underlying problem as NEW.",
    "lenses": "Each entry is a set of notes on a bug report. Score how likely ONE code fix would solve both it and NEW.\n"
              "'part' is only a guess. Something not mentioned is not a conflict."}
SCALE = "\nGive every candidate one score: 0 = certainly not, 3 = cannot tell, 6 = certainly."
NAMES = {"happened": "happened", "when": "happens when", "not_when": "does not happen when", "part": "part"}


def note(kind: str, read: dict[str, str]) -> str:
    if kind == "plain":
        return read["summary"]
    return "\n".join(f"{label}: {read[key] or 'not mentioned'}" for key, label in NAMES.items())


def compare(kind: str, query: int, candidates: list[int], notes: dict[int, str], cache: Path, asker=ask) -> dict[int, int]:
    """Candidate -> score. Candidates are shuffled, so the search order gives nothing away."""
    shown = shuffled(query, candidates)
    listed = "\n\n".join(f"--- c{i} ---\n{notes[n]}" for i, n in enumerate(shown, 1))
    text = f"--- NEW ---\n{notes[query]}\n\n{listed}\n\n--- TASK ---\n{TASKS[kind]}{SCALE}"
    parts = {f"c{i}": {"type": "integer", "minimum": 0, "maximum": 6} for i in range(1, len(shown) + 1)}
    form = {"type": "object", "properties": parts, "required": list(parts)}
    file = cache / (hashlib.sha256(json.dumps([MODEL, text, form]).encode()).hexdigest()[:24] + ".json")
    if file.exists():
        answer = json.loads(file.read_text())
    else:
        answer = asker(text, form)
        cache.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(answer))
    return {n: answer[f"c{i}"] for i, n in enumerate(shown, 1)}
