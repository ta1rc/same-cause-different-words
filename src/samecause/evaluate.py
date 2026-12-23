"""Score a search system. Each newer report searches only the reports that came before it."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    query: int
    answers: frozenset[int]  # earlier reports with the same cause
    group: int
    overlap: float  # best title overlap with any answer


def recall_at_k(ranked: list[int], answers: frozenset[int], k: int) -> float:
    """1 if a true match is in the top k, else 0. One match is enough to link the report to its cause."""
    return float(any(r in answers for r in ranked[:k]))


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else float("nan")


def by_group(cases: list[Case], hits: list[float]) -> float:
    """Average within each cause first, so one noisy incident with many reports counts once."""
    groups: dict[int, list[float]] = {}
    for case, hit in zip(cases, hits, strict=True):
        groups.setdefault(case.group, []).append(hit)
    return mean([mean(v) for v in groups.values()])
