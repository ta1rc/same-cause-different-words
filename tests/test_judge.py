from samecause.data import Report
from samecause.judge import judge, prompt, schema, shuffled

R = [Report(n, f"title {n}", "body", "2021") for n in range(1, 11)]


def test_ties_keep_search_order_and_scores_reach_the_right_report(tmp_path):
    flat = {f"c{i}": [3] for i in range(1, 11)}
    assert judge("plain", Report(50, "q", "", ""), R, tmp_path, lambda t, f: flat)[0] == list(range(1, 11))
    place = shuffled(51, list(range(1, 11))).index(7) + 1
    best = flat | {f"c{place}": [6]}
    assert judge("plain", Report(51, "q", "", ""), R, tmp_path, lambda t, f: best)[0][0] == 7


def test_both_judges_see_the_same_reports_and_the_same_maximum():
    plain, lenses = (prompt(k, R[0], R[1:]).split("--- TASK ---")[0] for k in ("plain", "lenses"))
    assert plain == lenses
    top = lambda k: (lambda a: a["items"]["maximum"] * a["maxItems"])(schema(k, 1)["properties"]["c1"])
    assert top("plain") == top("lenses") == 6


def test_cache_prevents_a_second_call(tmp_path):
    calls = []
    answer = lambda t, f: calls.append(1) or {f"c{i}": [1] for i in range(1, 11)}
    judge("plain", Report(52, "q", "", ""), R, tmp_path, answer); judge("plain", Report(52, "q", "", ""), R, tmp_path, answer)
    assert len(calls) == 1
