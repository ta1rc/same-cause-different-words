"""Step one: read ONE report alone, before the model sees any other report.

  plain   one-sentence summary (the control)
  lenses  the questions Nishant chose from five pairs, each fact with a quote

"Could one fix solve both?" needs two reports, so it belongs to step two.
"""
import hashlib
import json
import re
from pathlib import Path

from .data import Report
from .judge import MODEL, ask

CHARS = 1500
FACTS = ("happened", "when", "not_when")  # must be backed by the report's own words
GUESSES = ("missing", "part")  # the model's reading, never shown as fact
LENSES = FACTS + GUESSES

PLAIN = "Summarise the problem in this report in one English sentence. Use only what the report says."
QUESTIONS = """Fill in this form about the report. Copy each quote exactly from the report, never translated,
then answer in English in under 20 words.
Leave both the quote and the answer empty if the report does not say.
happened: what actually went wrong, ignoring what the person wanted.
when: the version, system, action or change that goes with the problem.
not_when: where or when the problem does NOT happen. Usually empty.
missing: one fact the report leaves out that would help find the cause.
part: your best guess at which part of VS Code is broken, as someone who knows the product."""


def clean(report: Report) -> str:
    body = re.sub(r"<!--.*?-->", "", report.body, flags=re.S)
    return f"{report.title}\n{body.strip()[:CHARS]}"


def form(kind: str) -> dict:
    def text(size: int) -> dict:
        return {"type": "string", "maxLength": size}
    if kind == "plain":
        parts = {"summary": text(300)}
    else:
        parts = {}
        for name in FACTS:
            parts |= {f"{name}_quote": text(160), name: text(160)}
        parts |= {name: text(120) for name in GUESSES}
    return {"type": "object", "properties": parts, "required": list(parts)}


def squash(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def supported(quote: str, source: str) -> bool:
    """Every line or comma-separated piece of a quote must appear in the report. Punctuation and case may differ."""
    pieces = [squash(p) for p in re.split(r"[\n,;]", quote) if squash(p)]
    return bool(pieces) and all(f" {p} " in f" {squash(source)} " for p in pieces)


def check(raw: dict, source: str) -> dict[str, str]:
    """Keep a fact only when its quote is really in the report. Returns lens -> text; "" means not known."""
    kept = {n: raw[n].strip() if supported(raw[f"{n}_quote"], source) else "" for n in FACTS}
    return kept | {n: raw[n].strip() for n in GUESSES}


def read(kind: str, report: Report, cache: Path, asker=ask) -> dict | None:
    """The model's raw answer for one report. With asker=None, only looks in the cache."""
    return fill(PLAIN if kind == "plain" else QUESTIONS, form(kind), report, cache, asker)


def fill(task: str, shape: dict, report: Report, cache: Path, asker=ask) -> dict | None:
    text = f"--- REPORT ---\n{clean(report)}\n\n--- TASK ---\n{task}"
    file = cache / (hashlib.sha256(json.dumps([MODEL, text, shape]).encode()).hexdigest()[:24] + ".json")
    if file.exists():
        return json.loads(file.read_text())
    if asker is None:
        return None
    answer = asker(text, shape)
    cache.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(answer))
    return answer
