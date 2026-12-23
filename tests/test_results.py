import numpy as np
import pytest

from samecause.results import END, START, hits, interval, regressions, replace_block, table


def test_not_found_is_a_miss_at_every_depth():
    assert hits([1, 10, 11, None], 10).tolist() == [1, 1, 0, 0]


def test_interval_resamples_causes_not_reports():
    a, b = np.array([1.] * 20 + [0.] * 5), np.zeros(25)
    as_one_incident = interval(a, b, [1] * 20 + [2, 3, 4, 5, 6])
    as_separate = interval(a, b, list(range(25)))
    assert as_one_incident[0] == as_separate[0] == pytest.approx(.8)
    assert as_one_incident[1] < as_separate[1]  # one big incident is weaker evidence


def test_table_is_rebuilt_from_places():
    t = table({"systems": [{"name": "search", "place": [1, 2, None, 40]}, {"name": "judge", "place": [1, 1, None, 40], "best": True}]})
    assert "| search | 25% | 50% |" in t and "| **judge** | 50% | 50% |" in t


def test_block_is_replaced_and_missing_markers_are_an_error():
    assert replace_block(f"a\n{START}\nold\n{END}\nb", "new") == f"a\n{START}\nnew\n{END}\nb"
    with pytest.raises(ValueError):
        replace_block("no markers", "new")


def test_regressions_name_the_cases():
    assert regressions([1, 5, 12, None], [1, 11, 3, None]) == ([1], [2])
