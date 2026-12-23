import json

import pytest

from samecause.audit import pairs, save
from samecause.data import Report


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "audit_pairs.json").write_text(json.dumps([{"id": 1, "new": 10, "old": 20, "a": "A", "b": "B", "words": "W"}]))
    (tmp_path / "audit_key.json").write_text(json.dumps({"1": "lookalike"}))
    return tmp_path


def test_page_never_receives_the_label_or_the_issue_numbers(folder):
    shown = pairs(folder, {n: Report(n, "title", "body", "2021-01-01") for n in (10, 20)})
    assert "lookalike" not in json.dumps(shown)
    assert set(shown["pairs"][0]) == {"id", "a", "b", "words", "originals"}


def test_answers_are_kept_and_the_first_one_stays_visible(folder):
    save(folder, {"id": 1, "verdict": "same", "reason": "both crash"})
    save(folder, {"id": 1, "verdict": "different", "reason": "other trigger"})
    kept = json.loads((folder / "audit_answers.json").read_text())["1"]
    assert (kept["verdict"], kept["first"]) == ("different", "same")


@pytest.mark.parametrize("bad", [{"id": 2, "verdict": "same", "reason": "long enough"}, {"id": 1, "verdict": "maybe", "reason": "long enough"}, {"id": 1, "verdict": "same", "reason": " "}])
def test_bad_answers_are_refused(folder, bad):
    with pytest.raises(ValueError):
        save(folder, bad)
