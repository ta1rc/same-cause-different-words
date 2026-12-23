"""Choose what the search model may learn from. The rules exist to stop answers leaking into training.

  train     causes whose reports are all from January to September 2020, using only links stated by the end of 2020
  validate  October to December 2020, used to choose settings, so the practice cases are never tuned on
  dropped   any cause that touches a 2021 report, directly or through a chain of links
"""
import random
from dataclasses import dataclass

from .data import HUMAN, Link, Report, cause_groups
from .evaluate import Case
from .links import HOME, statements

VALIDATE_FROM, KNOWN_BY = "2020-10-01", "2021-01-01"


@dataclass(frozen=True)
class Plan:
    train: dict[int, list[int]]  # cause -> its reports, oldest first
    validate: list[Case]
    dropped: int  # causes removed because they touch the practice or locked window


def human_links(issues: dict[int, dict], known_by: str | None = None) -> list[Link]:
    """Links people stated. The other issue may be outside what was fetched: two reports of it still share a cause."""
    out = []
    for n, issue in issues.items():
        for s in statements(issue):
            if s.who in HUMAN and s.repo == HOME and s.number != n and (known_by is None or s.when < known_by):
                out.append(Link(min(n, s.number), max(n, s.number), s.who, 0.0))
    return out


def members(group_of: dict[int, int], reports: dict[int, Report]) -> dict[int, list[int]]:
    out: dict[int, list[int]] = {}
    for n in sorted((n for n in group_of if n in reports), key=lambda n: (reports[n].created, n)):
        out.setdefault(group_of[n], []).append(n)
    return {g: ms for g, ms in out.items() if len(ms) > 1}


def plan(reports: dict[int, Report], issues: dict[int, dict], later: dict[int, dict]) -> Plan:
    """reports and issues: 2020. later: every issue in the practice and locked window."""
    everything = cause_groups(human_links(issues | later))  # all knowledge, used only to keep things apart
    held = {g for n, g in everything.items() if n in later}
    recent = {g for n, g in everything.items() if n in reports and reports[n].created >= VALIDATE_FROM}
    train, dropped = {}, 0
    for g, ms in members(cause_groups(human_links(issues, KNOWN_BY)), reports).items():
        if everything[ms[0]] in held:
            dropped += 1
        elif everything[ms[0]] not in recent:
            train[g] = ms
    window = {n: r for n, r in reports.items() if r.created >= VALIDATE_FROM}
    validate = [Case(q, frozenset(ms[:i]), g, 0.0) for g, ms in members(everything, window).items() if g not in held
                for i, q in enumerate(ms) if i]
    return Plan(train, validate, dropped)


def batches(train: dict[int, list[int]], size: int, seed: int, most: int = 4) -> list[list[tuple[int, int]]]:
    """One pass over the training causes as (newer, older) pairs.

    A cause gives at most `most` pairs, so one noisy incident cannot take over. It appears once per batch at most,
    because the other reports in a batch are used as wrong answers.
    """
    rng = random.Random(seed)
    queues = []
    for ms in train.values():
        pairs = []
        for i in rng.sample(range(1, len(ms)), min(most, len(ms) - 1)):
            pairs.append((ms[i], ms[rng.randrange(i)]))
        queues.append(pairs)
    out = []
    while any(queues):
        rng.shuffle(queues)
        queues.sort(key=len, reverse=True)  # long queues first, so they do not end up alone
        out.append([q.pop() for q in queues[:size] if q])
    rng.shuffle(out)
    return [b for b in out if len(b) > 1]
