# Same Cause, Different Words

**Two people can report the same bug in completely different words. Can a machine still tell they match?**

[![checks](https://github.com/ta1rc/same-cause-different-words/actions/workflows/checks.yml/badge.svg)](https://github.com/ta1rc/same-cause-different-words/actions/workflows/checks.yml)

One VS Code user wrote that [source control could not find their git repository](https://github.com/microsoft/vscode/issues/116126). Another wrote that [the terminal would not start](https://github.com/microsoft/vscode/issues/115784). The titles share no meaningful word, but a comment links them as duplicates.

I tested whether asking structured questions about each report ("lenses") finds matches like this better than a plain summary does. **The lenses did not show a benefit.** Finding out why was the most useful part.

📄 [Read the paper](paper/samecause-ieee.pdf) (4 pages, IEEE style, not peer reviewed) · [Full design and results log](DESIGN.md)

## Results

Each new report searches only the reports opened before it. The score is how often the right match comes first, over 113 development cases.

<!-- results:start -->
| Method | Right match first | Right match in top 10 |
|---|---|---|
| Keyword search (BM25) | 33% | 58% |
| Search by meaning (embeddings) | 47% | 79% |
| Six lenses, local 7B model | 50% | 79% |
| One-sentence summary, local 7B model | 56% | 79% |
| Claude, reading the same summaries | 63% | 79% |
| Claude, reading the full reports | 69% | 79% |
<!-- results:end -->

![Correct picks, wrong picks and matches never retrieved, for three methods](docs/outcomes.svg)

**These are development results.** Another 130 causes are locked for one final test, which has not been run.

## What I found

1. **A bot named most of the public matches.** In the three months I studied, only a bot had named the match in 60% of a public dataset's duplicate links (382 of 633). The reports were later marked as duplicates, but no person said of what. I used only the links people made.
2. **The simple version won.** The lenses scored 6 points below a plain summary (95% range: 14 below to 2 above). Reports often leave out the facts the lenses ask for.
3. **Search sets the ceiling.** Of the 35 cases Claude missed, search had already dropped the right report in 24.
4. **The small model cannot tell when it needs help.** Sending its closest calls to Claude worked no better than sending random ones.

## How it works

```
new report -> search earlier reports -> read each one alone -> compare the top 10 -> rank
              (embeddings)              (summary or lenses)    (learned weights)
```

- **No peeking:** each report is read before the model sees any other. A lens fact is dropped if its quote is not in the report.
- **Fair splits:** reports with the same cause stay on the same side of the development and test split.
- **Rules first:** the main comparison for the learned-lens and Claude tests was written down before the results.
- **Honest ranges:** uncertainty is measured by resampling whole causes, because reports about one incident are not independent.

## The idea behind it

Imagine a huge room full of pages. A few of them, in the right order, solve your problem. You cannot try every combination, so the skill is knowing what *not* to look at, and the best page may be filed where you would never look.

This project tests one small part of that idea: describing things by what they do instead of how they look. The paper includes a toy version of the room and the maths behind it.

## Run it

You need Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

**Quick check, no data needed:**

```bash
uv run pytest
uv run scripts/room.py
```

**Full experiment.** This also needs the [GitHub CLI](https://cli.github.com/), signed in, and [Ollama](https://ollama.com/). Reading the reports took several hours on an M2 laptop with 16 GB of memory.

```bash
ollama pull nomic-embed-text
ollama pull qwen2.5:7b-instruct-q4_K_M

# 1. Put vscode_bugs-combined.csv from GitBugs (see "Data") in data/raw/gitbugs_vscode, then fetch the issues
uv run scripts/fetch_issues.py 113400 120439 data/raw/vscode_2021q1

# 2. Work out who made each duplicate link
mkdir -p data/interim
uv run scripts/link_evidence.py data/raw/vscode_2021q1 data/raw/gitbugs_vscode data/interim/links.csv

# 3. Search, read, compare
uv run scripts/run_baseline.py
uv run scripts/read_reports.py
uv run scripts/run_learned.py
```

The Claude test uses `scripts/blind_claude.py` and the prompt in [`scripts/blind_prompt.txt`](scripts/blind_prompt.txt). Issues may have been edited or removed since I fetched them on 22 December 2026, so your numbers may differ slightly.

## What is where

| Path | Contents |
|---|---|
| `src/samecause/` | Search, lenses, weight learning, scoring |
| `scripts/` | One script per experiment |
| `tests/` | Automated tests |
| `web/` | Local pages for exploring reports and judging pairs |
| `paper/` | The paper and the code that draws it |
| `DESIGN.md` | Every rule, result and correction, in order |

## Data

Duplicate links come from [GitBugs](https://github.com/av9ash/gitbugs) (commit `eadf2d6`), described in [this paper](https://arxiv.org/abs/2504.09651). Reports come from the public [VS Code issue tracker](https://github.com/microsoft/vscode/issues). Issue text is not included in this repository.

## Limits

- The scores may be optimistic, because I used the development cases many times.
- I have checked 7 of 30 planned pairs by hand. Some links made by people may be wrong.
- Claude may have seen these public issues in training. Some of its batches also held related reports; a later check suggests this does not explain its lead.
- This covers one product and three months. Speed and cost were not measured.

## Next

Run the final test once. Then train the search model on known duplicates, since that is where most matches are lost.

**Nishant Patil**
