import numpy as np
import pytest

from samecause.data import Report
from samecause import search
from samecause.search import Search


class Letters:
    """A stand-in model: counts letters. It also counts how often it is asked to read."""
    calls = 0

    def read(self, texts, side):
        self.calls += 1
        v = np.array([[t.lower().count(c) for c in "abcdefghijklmnopqrstuvwxyz"] for t in texts], float) + 1e-6
        return v / np.linalg.norm(v, axis=1, keepdims=True)


def made(tmp_path, encoder=None):
    texts = ["zzz blank page", "terminal frozen", "terminal frozen again", "terminal frozen later"]
    reports = {i: Report(i, t, "", f"2021-01-0{i}") for i, t in enumerate(texts, 1)}
    return Search(reports, encoder=encoder or Letters(), cache=tmp_path)


def test_a_report_never_finds_itself_or_the_future(tmp_path):
    found = made(tmp_path).before([3, 1])
    assert found[3][0] == 2 and set(found[3]) == {1, 2} and found[1] == []


def test_new_text_searches_everything(tmp_path):
    assert [r.number for r, _ in made(tmp_path).find("terminal frozen", 2)][0] == 2


def test_reports_are_read_once(tmp_path):
    model = Letters()
    made(tmp_path, model), made(tmp_path, model)
    assert model.calls == 1


def test_missing_data_gives_one_clear_line(tmp_path, monkeypatch):
    monkeypatch.setattr(search, "ROOT", tmp_path)
    monkeypatch.setattr("sys.argv", ["samecause", "terminal will not open"])
    with pytest.raises(SystemExit, match="Not set up yet"):
        search.main()
