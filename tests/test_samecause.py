import pytest

from samecause.bm25 import BM25, tokenize
from samecause.data import Link, cause_groups, clean, split_groups
from samecause.evaluate import Case, by_group, recall_at_k


def test_clean_keeps_the_person_and_drops_the_machine():
    body = "<!-- template --> Screen is odd ![x](http://i/x.png)\n<details>GPU table</details> on 1.53.0"
    assert clean(body).split() == ["Screen", "is", "odd", "on", "1.53.0"]
    assert clean("Broken <details>never closed") == "Broken"
    assert clean(None) == ""


def test_tokenize_keeps_versions_whole():
    assert tokenize("The terminal on 1.53.0") == ["terminal", "1.53.0"]


def test_rare_word_beats_common_word():
    index = BM25()
    for n in range(10):
        index.add(n, ["terminal", "slow"])
    index.add(99, ["cxxabi", "slow"])
    assert index.search(["terminal", "cxxabi"])[0][0] == 99


def test_search_sees_only_what_was_added():
    index = BM25()
    assert index.search(["git"]) == []
    index.add(1, ["git"])
    assert [d for d, _ in index.search(["git"])] == [1]
    with pytest.raises(ValueError):
        index.add(1, ["git"])


def test_links_chain_into_one_group():
    g = cause_groups([Link(1, 2, "user", 0), Link(3, 2, "user", 0), Link(8, 9, "staff", 0)])
    assert g[1] == g[2] == g[3] == 1 and g[8] == g[9] == 8


def test_split_is_stable_and_seen_pairs_are_never_test():
    g = {n: n for n in range(1000)} | {115784: 115784, 116126: 115784}
    s = split_groups(g)
    assert s == split_groups(g) and s[115784] == "dev"
    assert 0.25 < sum(v == "dev" for v in s.values()) / len(s) < 0.35


def test_recall_and_group_average():
    assert recall_at_k([5, 7, 9], frozenset([9]), 3) == 1
    assert recall_at_k([5, 7, 9], frozenset([9]), 2) == 0
    cases = [Case(1, frozenset(), 1, 0)] * 3 + [Case(2, frozenset(), 2, 0)]
    assert by_group(cases, [1, 1, 1, 0]) == 0.5
