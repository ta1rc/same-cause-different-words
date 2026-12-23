"""Build the development cases. Test causes are counted but never returned."""
from .bm25 import tokenize
from .data import HUMAN, Link, Report, cause_groups, split_groups
from .evaluate import Case


def time_order(reports: dict[int, Report]) -> list[int]:
    return sorted(reports, key=lambda n: (reports[n].created, n))


def development_cases(reports: dict[int, Report], links: list[Link]) -> tuple[list[Case], list[Case], dict[int, str]]:
    """Returns cases from people's links, cases from bot-only links, and the split."""
    position = {n: i for i, n in enumerate(time_order(reports))}
    group_of = cause_groups([x for x in links if x.evidence in HUMAN])
    split = split_groups(group_of)

    def overlap(a: int, b: int) -> float:
        left, right = (set(tokenize(reports[n].title)) for n in (a, b))
        return len(left & right) / max(1, len(left | right))

    members: dict[int, list[int]] = {}
    for n, g in group_of.items():
        members.setdefault(g, []).append(n)
    people = []
    for g, ms in members.items():
        if split[g] == "dev":
            for q in ms:
                past = frozenset(m for m in ms if position[m] < position[q])
                if past:
                    people.append(Case(q, past, g, max(overlap(q, m) for m in past)))
    locked = {n for n, g in group_of.items() if split[g] == "test"}
    bot = []
    for x in links:
        if x.evidence == "bot" and not {x.older, x.newer} & locked:
            a, b = sorted((x.older, x.newer), key=position.get)
            bot.append(Case(b, frozenset([a]), b, overlap(a, b)))
    return people, bot, split
