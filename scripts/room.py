"""A toy version of Nishant's room: find the pages that, in the right order, turn the problem into the answer.

Each page is a function: it needs one state and produces another. Reading a page carefully costs 1.
Glancing at its labels is free, but labels can be wrong. This shows what follows from the assumptions below.
It is not evidence about real problems.

Usage: uv run scripts/room.py
"""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

PAGES, STATES, TOPICS, LENGTH = 20_000, 10_000, 20, 6
DISGUISED = 0.3   # chance that a needed page is filed under an unrelated topic
LABEL_OK = 0.9    # chance that one glance reads "needs" (or "produces") correctly
TRIALS = 400
BUDGETS = (0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 0.8, 1.0)


def room(rng):
    needs, produces = rng.integers(0, STATES, PAGES), rng.integers(0, STATES, PAGES)
    topic = rng.integers(0, TOPICS, PAGES)
    chain = rng.choice(PAGES, LENGTH, replace=False)
    stops = rng.choice(STATES, LENGTH + 1, replace=False)
    needs[chain], produces[chain] = stops[:-1], stops[1:]
    topic[chain] = np.where(rng.random(LENGTH) < DISGUISED, rng.integers(1, TOPICS, LENGTH), 0)  # the folder's topic is 0
    return needs, produces, topic, chain


def glance(true, rng, times):
    """`times` independent readings of one label."""
    return [np.where(rng.random(PAGES) < LABEL_OK, true, rng.integers(0, STATES, PAGES)) for _ in range(times)]


def follow(labels, true_in, true_out, start, seen, order):
    """Breadth first: open every page whose label matches a state we have reached. Reading reveals the truth."""
    index = defaultdict(set)
    for label in labels:
        for page, state in enumerate(label.tolist()):
            index[state].add(page)
    reached, edge = {start}, [start]
    for _ in range(LENGTH):
        nxt = []
        for state in edge:
            for page in sorted(index[state]):
                if page not in seen:
                    seen.add(page)
                    order.append(page)
                if true_in[page] == state and true_out[page] not in reached:
                    reached.add(int(true_out[page]))
                    nxt.append(int(true_out[page]))
        edge = nxt


def cost(order, chain, rng) -> int:
    """Pages read until the whole chain has been read. When the hunches run out, read the rest at random."""
    seen = np.zeros(PAGES, bool)
    seen[order] = True
    full = np.concatenate([np.array(order, int), rng.permutation(np.flatnonzero(~seen))])
    place = np.empty(PAGES, int)
    place[full] = np.arange(PAGES)
    return int(place[chain].max()) + 1


def plateau_one(q, length=LENGTH) -> float:
    """Every page on the chain must be labelled well."""
    return q**length


def plateau_both(q, length=LENGTH) -> float:
    """From behind, the search reads past the page that stopped the forward search.
    It fails only if the last bad 'produces' label is at or after the first bad 'needs' label."""
    return q**length * (1 + length * (1 - q))


def trial(seed):
    rng = np.random.default_rng([11, seed])
    needs, produces, topic, chain = room(rng)
    start, goal = int(needs[chain[0]]), int(produces[chain[-1]])
    out = {"random": cost([], chain, rng), "topic": cost(rng.permutation(np.flatnonzero(topic == 0)).tolist(), chain, rng)}
    front, back = glance(needs, rng, 2), glance(produces, rng, 2)
    for name, times, both in (("function", 1, False), ("function, both ends", 1, True), ("function, both ends, two glances", 2, True)):
        seen, order = set(), []
        follow(front[:times], needs, produces, start, seen, order)
        if both:
            follow(back[:times], produces, needs, goal, seen, order)
        out[name] = cost(order, chain, rng)
    return out


if __name__ == "__main__":
    runs = [trial(s) for s in range(TRIALS)]
    result = {}
    print("share of rooms solved after reading this share of the pages\n" + " " * 34 + "".join(f"{b:7.1%}" for b in BUDGETS))
    for name in runs[0]:
        c = np.array([r[name] for r in runs])
        result[name] = {"solved": [float((c <= b * PAGES).mean()) for b in BUDGETS], "median": float(np.median(c))}
        print(f"{name:34}" + "".join(f"{v:7.2f}" for v in result[name]["solved"]) + f"  median pages {np.median(c):.0f}")
    result["plateau"] = {"topic": plateau_one(1 - DISGUISED), "function": plateau_one(LABEL_OK),
                         "function, both ends": plateau_both(LABEL_OK),
                         "function, both ends, two glances": plateau_both(1 - (1 - LABEL_OK)**2)}
    print("formulas:", {k: round(v, 2) for k, v in result["plateau"].items()})
    result["budgets"] = BUDGETS
    out = Path(__file__).parents[1] / "data/interim/room.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result))
