# Same Cause, Different Words

**Finds bug reports that share one cause, even when people describe it in completely different words.**

[![checks](https://github.com/ta1rc/same-cause-different-words/actions/workflows/checks.yml/badge.svg)](https://github.com/ta1rc/same-cause-different-words/actions/workflows/checks.yml)

![Python](https://img.shields.io/badge/Python_3.13-3776AB?logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?logo=pytorch&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Transformers-FFD21E?logo=huggingface&logoColor=black)
![NumPy](https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-000000?logo=ollama&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?logo=pytest&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?logo=githubactions&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-000000?logo=threedotjs&logoColor=white)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.svg">
    <img src="docs/hero-light.svg" alt="Report A says source control finds no git repository. Report B says the terminal will not start. Both happen because VS Code 1.53 needs a newer system library than that Linux version has." width="860">
  </picture>
</p>

## The problem

These are two real VS Code reports: [one](https://github.com/microsoft/vscode/issues/116126) says source control cannot find a git repository, [the other](https://github.com/microsoft/vscode/issues/115784) says the terminal will not start. Their titles share no meaningful word, but one missing library causes both.

A team that cannot see this counts one problem as two, and may fix the wrong thing first. This project builds the search that connects such reports, and measures how well it really works on 5,740 real ones.

**[Read the paper](paper/samecause-ieee.pdf)** (IEEE style, not peer reviewed) · **[Design and results log](DESIGN.md)**

## Results

Every new report searches only the reports opened before it, as it would on the day it arrived. Scores cover 113 practice cases whose match was stated by a person.

<!-- results:start -->
| Method | Right match first | Right match in top 10 |
|---|---|---|
| Keyword search (BM25) | 33% | 58% |
| Search by meaning (embeddings) | 47% | 79% |
| **Search by meaning, trained on past duplicates** | 54% | 82% |
| Six lenses, local 7B model | 50% | 79% |
| One-sentence summary, local 7B model | 56% | 79% |
| Claude, reading the same summaries | 63% | 79% |
| Claude, reading the full reports | 69% | 79% |
| Trained search, then one-sentence summary, local 7B model | 57% | 82% |
<!-- results:end -->

**Training the search model gave most of the benefit, almost for free.** It takes about 0.03 seconds per report. The 7B summary step adds about 20 seconds for a gain of 3 points, which is too small to be sure of. Claude reading full reports is still the most accurate.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/outcomes-dark.svg">
    <img src="docs/outcomes-light.svg" alt="Where the right match landed for each method: first, in the top 10, or not in the top 10. The table above holds the same results." width="824">
  </picture>
</p>

**These are practice results.** Another 130 causes are locked for one final test, which has not been run.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/pipeline-dark.svg">
    <img src="docs/pipeline-light.svg" alt="Pipeline: new report, search, read, compare, rank" width="856">
  </picture>
</p>

1. **Search** turns each report into a vector and keeps the ten closest earlier ones. The model was fine-tuned in PyTorch on 2,720 causes from 2018 to 2020, all older than the reports it is tested on.
2. **Read** summarises each report on its own, before the model sees any other. That stops details leaking from one report into another.
3. **Compare** scores the new summary against the ten. The order is shuffled, so the model cannot win by always picking the first.
4. **Rank** combines the clues with weights learned from other causes, never from the one being tested.

## What I found

1. **Training search on past duplicates works.** The right match reaches the top 10 in 82% of cases, up from 79% (+3.5 points, 95% range +0.9 to +7.1). It brought back 4 lost matches and lost none, and two repeat runs with different random seeds gave the same result. On the 194 separate cases used to choose the settings, the three runs gained 1.5 to 3.1 points.

   > *"Forced strikethrough on the word 'name' in console.log"* and *"Global variable `name` is marked deprecated"* are [one](https://github.com/microsoft/vscode/issues/117392) [problem](https://github.com/microsoft/vscode/issues/114725). The match moved from 17th place to 3rd.

2. **My first idea lost to a simpler one.** I expected six structured questions about each report ("lenses") to beat a one-sentence summary. They scored 6 points lower (95% range: 14 below to 2 above). Reports often leave out the facts the lenses ask for.
3. **Search sets the ceiling.** With the original search, Claude read the full reports and still missed 35 cases. In 24 of them, search had already dropped the right one. That is why I trained search next.
4. **A bot named most of the public matches.** For 60% of a public dataset's duplicate links in this period (382 of 633), only a bot had named the match. Those reports were later marked as duplicates, but no person said of what. I used only the links people made.
5. **The small model cannot tell when it needs help.** Sending its closest calls to Claude worked no better than sending random ones.

## What broke, and what it taught me

| What went wrong | How it was found | What changed |
|---|---|---|
| Only 4% of the public dataset's links had both reports in the file | Counted before building anything | Collected the full three months from GitHub instead |
| For 60% of its links, only a bot had named the match | Traced every link to the comment behind it | Kept only the 379 links people made |
| The small model sometimes described a different report from the one it was given (up to 26 of 89 cases) | Checked which report each description was closest to | Each report is now read alone, first |
| Some batches in the Claude test held related reports | One of the test runs flagged it | Rechecked on the 69 clean cases, and the lead held |
| Training filled the laptop's memory | The machine slowed to a crawl | Trained only the top 4 of 12 layers, capped memory, and split each step into slices that give the same gradient |

## How the results are protected

- **No leaks:** a cause is dropped from training if any chain of links joins it to a later report. A script checks this.
- **Rules first:** the main comparison and the bar for success are written in the [design log](DESIGN.md) before each main test runs.
- **Honest ranges:** uncertainty comes from resampling whole causes, because reports about one incident are not independent.
- **Checked on every push:** GitHub Actions runs the tests, recalculates the results table from [saved results](evals/results.json), and fails if the two differ or a score drops below its floor.
- **Quality gate:** `scripts/eval_search.py --gate` reruns the real search, fails if it got worse, and lists the cases it lost.

## Where the idea came from

<p align="center"><img src="web/sketch.jpg" alt="My hand drawing from February 2026: an event enters a window, passes through a tube of filters and a lens, and reaches a thinking retina" width="640"></p>

I drew this in February 2026. An event comes in, a series of filters strips it down, and something at the end recognises it.

The bigger question is about intuition. Imagine a huge room full of pages, where a few of them, in the right order, solve your problem. You cannot try every combination, so the skill is knowing what *not* to look at. The best page may also be filed where you would never look. This project tests one small part of that: matching things by what they do instead of how they look. The [paper](paper/samecause-ieee.pdf) works through the maths, with a toy version of the room.

## Run it

You need [uv](https://docs.astral.sh/uv/). It installs everything else.

**Quick check, no data needed:**

```bash
uv sync
uv run pytest
uv run scripts/check_results.py
```

**Search from the terminal**, after the full setup below:

```bash
uv run --group train samecause "The terminal will not open after the update"
```

<details>
<summary><b>Full setup and every experiment</b></summary>

This also needs the [GitHub CLI](https://cli.github.com/), signed in, and [Ollama](https://ollama.com/). It ran on an M2 laptop with 16 GB of memory. Reading and training take several hours.

```bash
ollama pull nomic-embed-text
ollama pull qwen2.5:7b-instruct-q4_K_M

# 1. Fetch the issues. Put vscode_bugs-combined.csv from GitBugs in data/raw/gitbugs_vscode first
uv run scripts/fetch_issues.py 113400 120439 data/raw/vscode_2021q1
uv run scripts/fetch_issues.py 87760 113399 data/raw/vscode_2020
uv run scripts/fetch_issues.py 41000 87759 data/raw/vscode_2018_2019

# 2. Work out who named each match
mkdir -p data/interim
uv run scripts/link_evidence.py data/raw/vscode_2021q1 data/raw/gitbugs_vscode data/interim/links.csv

# 3. Search, summaries and lenses
uv run scripts/run_baseline.py
uv run scripts/read_reports.py
uv run scripts/run_learned.py

# 4. Train search, then test it
uv run scripts/plan_training.py --history
uv run --group train scripts/train_search.py history 0
cp data/models/history_2e-05_seed0_pass2.pt data/models/search.pt
uv run --group train scripts/eval_search.py tuned data/models/search.pt
uv run --group train scripts/rerank_tuned.py

# 5. Open the local web pages at http://localhost:8123
uv run python -m samecause.server
```

The Claude test uses `scripts/blind_claude.py` and the prompt in [`scripts/blind_prompt.txt`](scripts/blind_prompt.txt). Issues may have been edited since I fetched them in December 2026, so numbers may differ slightly.

</details>

## Project structure

```
src/samecause/
  data.py, links.py     load reports, and find who named each match
  bm25.py, embed.py     keyword search and search by meaning
  training.py, tune.py  choose leak-free training data, fine-tune in PyTorch
  search.py             the trained search, also a terminal command
  percept.py, compare.py, learn.py   summaries, lenses, scoring, learned weights
  results.py            published numbers, recalculated from saved results
scripts/                one script per experiment
tests/                  51 tests
evals/                  saved per-case results and the lowest scores allowed
web/                    local pages for exploring matches
paper/                  the paper and the code that draws it
```

## Tech stack

Python with PyTorch and Hugging Face Transformers for training, NumPy for search and scoring, and Ollama to run Qwen2.5 7B and Nomic Embed locally. pytest and GitHub Actions check it, uv manages packages, and the web pages use Three.js and GSAP.

## Limits

- The practice cases were used many times, so scores may be a little high. The trained model was scored on them only after its settings were chosen.
- The gain in first place was 6 to 7 points here but only 0.5 to 1.5 on the separate validation cases, so it may be partly luck.
- Pairs with little shared wording are still hard: 68% reach the top 10, against 100% of the rest.
- I have checked 7 of 30 planned pairs by hand. Some links made by people may be wrong.
- Claude may have seen these public issues in training.
- This covers one product and three months. Times come from one busy laptop.

## Next

1. Finish the hand checks, then run the locked test once.
2. Give each cause a growing case file, so the 30th report of a bug is easier to place than the 2nd.
3. Build a small "room" of real problems with known but disguised solutions, and test the bigger idea directly.

## Data

Duplicate links come from [GitBugs](https://github.com/av9ash/gitbugs) (commit `eadf2d6`), described in [this paper](https://arxiv.org/abs/2504.09651). Reports come from the public [VS Code issue tracker](https://github.com/microsoft/vscode/issues). Issue text is not included here.

**Nishant Patil**
