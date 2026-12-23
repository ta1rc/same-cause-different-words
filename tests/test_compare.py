from samecause.compare import compare, note


def test_scores_return_to_the_right_candidate(tmp_path):
    notes = {n: f"note {n}" for n in range(1, 6)}

    def asker(text, form):
        blocks = text.split("--- TASK ---")[0].split("--- c")[1:]
        return {f"c{b.split(' ')[0]}": int(b.split("note ")[1].strip()) for b in blocks}
    assert compare("plain", 1, [2, 3, 4, 5], notes, tmp_path, asker) == {2: 2, 3: 3, 4: 4, 5: 5}


def test_empty_lens_is_shown_as_not_mentioned():
    assert "does not happen when: not mentioned" in note("lenses", {"happened": "x", "when": "y", "not_when": "", "part": "z"})
