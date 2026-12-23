from samecause.data import Report
from samecause.percept import FACTS, GUESSES, check, supported


def test_quote_must_be_in_the_report():
    source = "Terminal fails on RHEL 7.9.\nIt worked in 1.52"
    assert supported("terminal fails on RHEL 7.9", source)
    assert supported("RHEL 7.9. It worked", source)
    assert supported("Terminal fails, it worked in 1.52", source)  # two real pieces joined
    assert not supported("Terminal fails, on Ubuntu", source)
    assert not supported("fails on Ubuntu", source)
    assert not supported("", source)
    assert not supported("term", source)  # part of a word is not a quote


def test_unsupported_facts_are_dropped_but_guesses_stay():
    raw = {f"{n}_quote": "made up" for n in FACTS} | {n: "x" for n in FACTS + GUESSES}
    raw["happened_quote"] = "it broke"
    kept = check(raw, "Today it broke")
    assert kept["happened"] == "x" and kept["when"] == "" and kept["part"] == "x"
