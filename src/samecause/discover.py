"""Level 2: find new questions in the mistakes, and keep one only if it earns its place.

A question is proposed from one half of the practice causes and judged on the other half,
so it cannot pass just by fitting the mistakes it came from.
"""
import numpy as np

from .data import Report
from .learn import held_out
from .percept import clean, supported

# From Nishant's notes on practice pairs 1 to 5, written before the answers were opened.
FROM_NISHANT = {
    "pattern": "Does it happen every time, often, or only sometimes?",
    "recovery": "What makes the problem go away, or does it clear up by itself?",
    "stage": "How far does the action get before it fails: not at all, partly, or finished with a wrong result?"}

ASK = """A search tool looked for an earlier report with the same cause as NEW. It chose WRONG, but the correct one was RIGHT.
We already ask: what happened, under what conditions, where it does not happen, what is missing, which part is broken,
how often it happens, what makes it go away, and how far the action gets.
Suggest ONE different, general question in English that could be asked of any bug report, where NEW and RIGHT would give the same
answer and WRONG a different one. Do not name a feature from these reports in the question.
First give each report's answer, then write the question. If no such question exists, leave the question empty."""


def halves(causes: list[int]) -> tuple[set[int], set[int]]:
    """Fixed split: propose from the first set, judge on the second."""
    order = np.random.default_rng(2).permutation(sorted(set(causes))).tolist()
    return set(order[::2]), set(order[1::2])


def mistake(new: Report, right: Report, wrong: Report) -> tuple[str, dict]:
    shown = "\n\n".join(f"--- {name} ---\n{clean(r)}" for name, r in (("NEW", new), ("RIGHT", right), ("WRONG", wrong)))
    parts = {k: {"type": "string", "maxLength": 160} for k in ("new_answer", "right_answer", "wrong_answer", "question")}
    return f"{shown}\n\n--- TASK ---\n{ASK}", {"type": "object", "properties": parts, "required": list(parts)}


def quality(cases, causes) -> float:
    """How strongly held-out scores favour the true match. Smoother than counting first places. Each cause counts once."""
    by_cause: dict[int, list[float]] = {}
    for (_, hit), z, c in zip(cases, held_out(cases, causes), causes, strict=True):
        by_cause.setdefault(c, []).append(float(np.logaddexp.reduce(z[hit]) - np.logaddexp.reduce(z)))
    return float(np.mean([np.mean(v) for v in by_cause.values()]))


def choose(clues: list[np.ndarray], hits: list[np.ndarray], causes: list[int], base: list[int], extra: list[int],
           gain: float = 0.02) -> list[int]:
    """Add the most helpful question, one at a time, and stop when none improves by at least `gain`."""
    def score(columns):
        return quality([(x[:, columns], h) for x, h in zip(clues, hits, strict=True)], causes)
    kept, best = list(base), score(base)
    while left := [e for e in extra if e not in kept]:
        top, column = max((score(kept + [e]), e) for e in left)
        if top < best + gain:
            break
        kept, best = kept + [column], top
    return kept


# Kept from scripts/propose_questions.py: the only suggestions general enough to ask about any report.
FROM_MISTAKES = {
    "kind": ["looks wrong", "behaves wrong", "crashes or will not start", "slow or freezes", "not a bug", "not stated"],
    "scope": ["one item", "some items", "everything", "not stated"]}

# Written as statements: when these were questions, the model copied the questions back as its quotes.
EXTRA_ASK = """Fill in this form about the report above. Every quote must be the reporter's own words, copied exactly and never translated.
Most reports do not mention all of these. When the reporter does not say, leave both the quote and the answer empty.
Otherwise answer in English in under 15 words.
pattern: how often it happens, such as always, often or sometimes.
recovery: what the reporter found makes the problem go away, or that it clears up by itself. Not your own advice.
stage: how far the action got before failing, such as nothing happens, stops partway, or finishes with a wrong result.
Then choose one label each.
kind: whether the main problem is how something looks, how it behaves, a crash, or slowness.
scope: whether it affects one item (one file, button or setting), some items, or everything of that type."""


def extra_form() -> dict:
    parts = {}
    for name in FROM_NISHANT:
        parts |= {f"{name}_quote": {"type": "string", "maxLength": 120}, name: {"type": "string", "maxLength": 100}}
    parts |= {name: {"type": "string", "enum": labels} for name, labels in FROM_MISTAKES.items()}
    return {"type": "object", "properties": parts, "required": list(parts)}


def check_extra(raw: dict, source: str) -> dict[str, str]:
    """Same rule as the first six: no real quote, no fact. "not stated" counts as not known."""
    kept = {n: raw[n].strip() if supported(raw[f"{n}_quote"], source) else "" for n in FROM_NISHANT}
    return kept | {n: "" if raw[n] == "not stated" else raw[n] for n in FROM_MISTAKES}
