"""BM25 keyword search. A shared rare word counts for much, a common word for little, and long reports get no free win.

Reports are added in time order, so a search can only see the past, and word rarity is also judged from the past.
"""
import math
import re
from collections import Counter, defaultdict

STOP = frozenset("a an and are as at be by for from i in is it my of on or that the this to when with".split())


def tokenize(text: str) -> list[str]:
    """Words, plus versions such as 1.53.0 kept whole."""
    return [w for w in re.findall(r"\d+(?:\.\d+)+|\w+", text.lower()) if w not in STOP]


class BM25:
    def __init__(self, k1: float = 1.2, b: float = 0.75):
        self.k1, self.b = k1, b
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        self.length: dict[int, int] = {}
        self.total = 0

    def add(self, doc: int, tokens: list[str]) -> None:
        if doc in self.length:
            raise ValueError(f"report {doc} was already added")
        self.length[doc] = len(tokens)
        self.total += len(tokens)
        for word, count in Counter(tokens).items():
            self.postings[word].append((doc, count))

    def search(self, tokens: list[str], k: int = 10) -> list[tuple[int, float]]:
        n = len(self.length)
        if not n:
            return []
        mean = self.total / n or 1.0
        scores: dict[int, float] = defaultdict(float)
        for word in set(tokens):
            found = self.postings.get(word, [])
            rarity = math.log(1 + (n - len(found) + 0.5) / (len(found) + 0.5))
            for doc, count in found:
                norm = self.k1 * (1 - self.b + self.b * self.length[doc] / mean)
                scores[doc] += rarity * count * (self.k1 + 1) / (count + norm)
        return sorted(scores.items(), key=lambda s: (-s[1], s[0]))[:k]
