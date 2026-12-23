import pytest

from samecause.data import Report
from samecause.judge import judge, scores, shuffled
from samecause.server import App


def app():
    a = App.__new__(App)
    a.reports, a.cases = {1: Report(1, "t", "b", "2021")}, {1: {}}
    return a


def test_own_text_becomes_a_report_and_bad_input_is_refused():
    r = app().new_report({"text": "Title here\nbody"})
    assert (r.title, r.body) == ("Title here", "body") and r.number < 0
    for bad in ({"text": "short"}, {"text": "x" * 5000}, {"query": 999}, {}):
        with pytest.raises(ValueError):
            app().new_report(bad)


def test_scores_undo_the_shuffle_and_cache_only_never_asks(tmp_path):
    numbers = list(range(10, 20))
    answer = {f"c{i}": [i] for i in range(1, 11)}
    assert scores(5, numbers, answer) == {n: [i] for i, n in enumerate(shuffled(5, numbers), 1)}
    assert judge("lenses", Report(5, "", "", ""), [Report(n, "", "", "") for n in numbers], tmp_path, None) is None
