# Samecause (working name)

**Question:** when two people describe one failure in different words, does comparing the *structure* of their reports find the match better than comparing the wording? When does it not?

## 1. Use case: the days after a release

A new VS Code version ships and reports pour in. A triage engineer must decide, for each one: is this a known failure, a new one, or too vague to tell?

Real example, both reports on version 1.53.0 and RHEL 7.9:

| | What the reporter saw |
|---|---|
| [#116126](https://github.com/microsoft/vscode/issues/116126) | Source control says the folder has no git repository |
| [#115784](https://github.com/microsoft/vscode/issues/115784) | The terminal fails to launch with a missing C++ library version |

The titles share no meaningful words. The first was closed with a comment calling it a duplicate of the second. The shared structure is *new release + old operating system + a component that fails to start*.

**Input:** one new report, and only the reports that existed before it.
**Output:** `SAME` with the match and evidence, `NEW`, or `UNSURE` with the one question worth asking the reporter.

VS Code issues stand in for customer feedback. They are more technical than typical feedback, so results may not transfer.

## 2. What we checked first (22 Dec 2026)

Random sample of 100 one-to-one VS Code pairs from GitBugs; 98 could be read on GitHub.

| Check | Result |
|---|---|
| Titles share no meaningful word | 25 of 98 |
| A comment explicitly confirms the duplicate link | 87 of 98 |
| Not confirmed, among the 25 zero-overlap pairs | 6 (24%) |
| Not confirmed, among the other 73 | 5 (7%) |

"Not confirmed" does not mean wrong: the script read only the first 12 comments per issue and used a simple pattern. But at least one label is plainly wrong: the maintainer linked an issue in *another repository* and the dataset kept only the number.

**Consequence:** the hardest pairs also have the least certain labels. Testing on them unaudited would partly measure label noise. Auditing them is part of the contribution.

### The full file (GitBugs commit `eadf2d6`)

| Check | Result |
|---|---|
| Reports in the file | 32,829 |
| Distinct duplicate links | 8,645 |
| Links with **both** reports in the file | 371 (4%) |
| Links with neither report | 5,017 (58%) |

In a random sample, all 60 reports in the file carried VS Code's `bug` label. Of 59 linked reports missing from it, 47 were labelled `*duplicate`. The file appears to hold only confirmed bugs, so most duplicates were filtered out.

**Consequence:** the file cannot be our search pool. Its links are still useful as leads. We will fetch every issue in one time window from GitHub instead.

| Window | Issue-number span | Links inside |
|---|---|---|
| **Jan to Mar 2021** (includes the 1.53 example) | 6,643 | 636 |
| Jan to Jun 2021 | 14,086 | 1,259 |
| Jan to Mar 2023 | 8,524 | 258 |

We choose Jan to Mar 2021. The span includes pull requests, which we drop. A report whose match is older than the window must not be labelled `NEW`; it is excluded or its match is added.

Reproduce with `scripts/profile_data.py` and `scripts/coverage.py`.

### The window we fetched (Jan to Mar 2021)

5,740 issues, with no gaps in the number range. For each duplicate link inside the window we asked: who said so?

| Who named the match? | GitBugs links | All links found |
|---|---|---|
| A person | 239 | 379 |
| Only a bot | 382 | 382 |
| No clear statement | 12 | 12 |
| **Total** | **633** | **773** |

**For 60% of the GitBugs links in this window, only VS Code's "Experimental duplicate detection" bot named the match.** It guesses from similar text and lists up to five candidates.

*Corrected 23 Dec 2026.* We first wrote that these links were "supported only by a bot". That was too strong. The 382 links come from 131 reports, and all 131 were later labelled `*duplicate` (the label was added by a person in 40 and through a bot account in 91). So each is probably a duplicate of *something*. But no comment by a person names which report it matches. In 304 of the 382 links the bot had offered five candidates, and GitBugs often recorded several of them as true.

Median title overlap is 0.80 for bot-only links and 0.17 for links a person made. **Read the 0.80 with care:** 254 of the 382 bot-only links involve automatic "TS Server fatal error" titles, which are near-identical by design. Among the 82 other bot-only links we scored, the median is 0.11. So bot links are weak evidence because no person confirmed them; we have *not* shown that they reward matching wording. Keyword search in fact scores lower on them (section 6).

This covers one window. The bot may not have run in others, so the share must not be quoted for all of GitBugs. A bot-only link can also be correct; it just is not independent evidence.

**Test set source:** the 379 links a person made. Of these, 204 have title overlap below 0.2, including 97 with none. The bot had also suggested 30 of the 379.

**Known risks**
- 297 other reports point to a match older than the window. They are never counted as `NEW`.
- 1,433 descriptions were edited after posting, so some may contain later knowledge. We flag them and check results without them.
- Many reports share an automatic title such as "TS Server fatal error". We sample by cause group, so one incident cannot dominate.
- Evidence is found by text patterns. Every pair in the test set is still read by a person.

Reproduce with `scripts/fetch_issues.py` and `scripts/link_evidence.py`.

## 3. What exists, and what is left

| Work | What it settles | What we take or add |
|---|---|---|
| [Cupid](https://arxiv.org/abs/2308.10022) | LLM keywords plus classic retrieval beat earlier methods; Recall@10 of 0.60 to 0.65 | LLM extraction is **not new**. We must beat a plain LLM rewrite |
| [Jahan & Rahman](https://arxiv.org/abs/2212.09976) | Existing methods do poorly on differently worded duplicates, which often lack key details | Report that group separately; allow `UNSURE` |
| [How Far Are We?](https://arxiv.org/abs/2212.00548) | Old data and tracker choice distort results; a simple method often wins | Strong simple baselines, tests ordered by time |
| [Description-Based Similarity](https://arxiv.org/abs/2305.12517) | Ordinary embeddings are weak at matching abstract descriptions | Supports searching on an abstraction |
| [Clio](https://arxiv.org/abs/2412.13678) | Extract facets with an LLM, then cluster, at scale | Same first step, different goal |
| [Enterpret: stability](https://arxiv.org/abs/2610.08036) | A fixed taxonomy makes answers repeatable. It says it does not measure correctness | We measure correctness against audited labels |
| [Enterpret: taxonomies](https://arxiv.org/abs/2610.09377) | Plausible trees can still be useless. Its LLM-judged checks had no human-agreement study | We measure agreement with human labels |

**Our claim, if the results support it:** evidence that a public benchmark's labels partly come from a text-similarity bot, an audited test set for same-cause, different-words reports, and a controlled answer on whether structure helps beyond rewriting.

## 4. The percept

| Field | Meaning | #116126 |
|---|---|---|
| `context` | Where it happens | 1.53.0, RHEL 7.9 |
| `trigger` | What changed or was done | Upgrade |
| `expected` | What should happen | Repository is detected |
| `observed` | What happened | "No git repository"; issue reporter will not open |
| `contrast` | When it does *not* happen | Works on 1.52.1 |
| `hypotheses` | Possible mechanisms, each with a weight | A bundled component is incompatible with the OS |
| `unknowns` | Missing facts that would decide it | Does the terminal start? Any library error? |

Rules: observed fields must cite words in the report. Hypotheses are marked as guesses. Maintainer comments and labels are never given to the model, because they contain the answer.

### Version 1 of the form (Nishant's choice, 22 Dec 2026)

After five pairs by hand, Nishant kept two lenses: *what actually happened* and *under what conditions*. The rest fold into them:

| Box | Meaning |
|---|---|
| `happened` | What went wrong, apart from what the person wanted |
| `happens_when` | Version, system, action or change |
| `not_when` | Where or when it works |
| `not_mentioned` | Missing facts that would help |

"Could one fix solve both?" becomes the verifier's question. The larger table above is kept as a comparison: if two lenses do as well, the simpler form wins.

**First trial:** a local model (qwen2.5 7B) filled the form for 6 reports, about 10 seconds each. All were valid. One contained an invented fact: for #117392 it claimed the problem is absent on other versions and systems, while the report only says other *words* are fine. Every filled box therefore needs a supporting quote, checked by code.

## 5. The mathematics

**Search.** Mix wording with structure, field by field:

    score(q, d) = a * text(q, d) + (1 - a) * sum_f w_f * sim(q_f, d_f)

`a` and `w_f` are chosen on development data only. If the best `a` is near 1, structure adds little.

**Decide.** The verifier gives `p = P(same cause | q, d)`, calibrated on development data. With costs for a wrong merge (`Cm`), a missed match (`Cs`) and asking (`Ca`), choose the smallest of:

    SAME: (1 - p) * Cm      NEW: p * Cs      UNSURE: Ca

A wrong merge hides a real bug, so `Cm > Cs`.

**Look again.** Over the remaining candidate causes C, ask the question expected to remove the most uncertainty:

    best question = argmax_x  H(C) - E_answer[ H(C | answer to x) ]

## 6. Experiment

| | System | Why it is there |
|---|---|---|
| A | BM25 keyword search | Hard to beat |
| B | Embeddings | The usual approach |
| C | A + B | The real baseline |
| D | C + plain LLM summary | **Control:** is any gain just from rewriting? |
| E | C + percept | The idea |
| F | E + verifier | Is the final decision trustworthy? |

- **Data:** 5,740 issues from Jan to Mar 2021; about 100 audited pairs drawn from the 379 links a person made, plus hard lookalikes and reports with no earlier match. Audited pairs come from the locked causes; tuning uses only the development causes.
- **Search metric:** Recall@10 by word-overlap group, with paired bootstrap intervals.
- **Decision metrics:** wrong-merge rate, coverage, calibration.
- **Operations:** cost and time per report, invalid outputs, change between repeated runs.
- **Success, fixed now:** E beats D on low-overlap pairs with a 95% interval above zero, and loses no more than 2 points elsewhere. Otherwise we report that it did not.

### First results: systems A, B and C, development cases only

| Cases | Count | A keywords | B meaning | C both |
|---|---|---|---|---|
| **Top 10**, all links made by people | 113 | 58% | **79%** | 68% |
| Titles share no words | 14 | 29% | 29% | 29% |
| Title overlap above 0, below 0.2 | 48 | 42% | **75%** | 58% |
| Title overlap 0.2 and up | 51 | 80% | **96%** | 88% |
| **First place**, all | 113 | 33% | **47%** | 45% |
| **Top 50**, all | 113 | 68% | 88% | 88% |

B is `nomic-embed-text`; C merges the two lists by rank. In the top 10, B beats A by 21 points (95% range 13 to 33) and beats C by 11 (5 to 19), resampling whole causes.

- **B replaces C as the baseline to beat.** Equal-vote merging lets the weaker list pull down the stronger one.
- **Wording is a smaller obstacle than we assumed.** Embeddings handle most low-overlap pairs. The 14 zero-overlap cases stay hard, but are too few for a firm claim.
- **The largest gap is ordering.** The match is in B's top 50 for 88% but in first place for only 47%. Choosing among plausible candidates is where structure has most room to help.

Two incidents supply 33 of the 113 cases; counting each cause once, B's top-10 figure is still 79%.

Causes are split into 62 for development and 130 locked for testing. The split is made by cause, so one incident never sits on both sides. Reproduce with `uv run scripts/run_baseline.py`.

About 100 pairs can reveal only fairly large effects. An unclear result is possible and will be reported as such.

### Second result: judges D and E, development cases only (22 Dec 2026)

Each judge (`qwen2.5:7b`) reorders the top 10 from B. The measure is the true match in first place.

| | Cases | B search | D plain judge | E lenses |
|---|---|---|---|---|
| All | 113 | 0.47 | 0.50 | 0.45 |
| Title overlap below 0.2 | 62 | 0.23 | 0.31 | 0.24 |
| Title overlap 0.2 and up | 51 | 0.76 | 0.73 | 0.71 |

E minus B: -0.02 (95% range -0.09 to +0.03). E minus D: -0.04 (-0.11 to +0.01). D minus B: +0.03 (-0.02 to +0.07). **No judge is clearly better than search, and the lenses show no benefit as tested.**

What went wrong, from `scripts/check_judge.py`: the description of the new report was closer in meaning to one of the other candidates in 26 of 89 cases for E and 8 of 89 for D. This is an automatic check and includes false alarms, but the worst cases plainly describe another report. E did worst in those cases (0.38, against 0.50 for B). In the other 63 it scored 0.65 against 0.63. That split was made after seeing the results, so it suggests a cause and is not evidence that the lenses work. The top score was tied in 65 of 89 cases for E and 67 for D, so search order decided most of them.

Next version (E2): write the percept from the new report alone, with a quote for each fact, before the model sees any candidate. Then compare. Run D the same way, so the comparison stays fair.

### Rules for the next test, written before any result (23 Dec 2026)

Nishant asked for two changes: use every lens from the five pairs, and let the system learn from past matches.

**Step one, each report alone.** The control writes a one-sentence summary. The lens version fills in a form. A fact whose quote is not in the report is dropped.

**Step two, compare with the 10 candidates.** Each lens becomes one clue:

| Lens | Clue |
|---|---|
| What happened? | New `happened` against old `happened` |
| Under what conditions? | New `when` against old `when` |
| Where does it not happen? | New `not_when` against old `when` (a likeness here may count against a match) |
| What is missing? | New `missing` against the old report's text: does it supply the missing fact? |
| What would an expert see? | Guessed broken part against guessed broken part |
| Could one fix solve both? | The model scores the finished forms, 0 to 6 |

The control gets search, summary likeness, and the same model score from summaries.

**Learning.** `learn.py` learns one weight per clue from causes already solved. It starts from "trust search only". Each cause is scored with weights learned without that cause. The pull back to the start is fixed at 1 and is not tuned.

**Main comparison:** all lenses against the control, both learned, true match in first place, all 113 development cases, resampling whole causes. Also reported: against search; two lenses against all; equal weights against learned; and accuracy after learning from 0, 5, 10, 20, 40 and all other causes. Lenses are called helpful only if the 95% range against the control is above zero.

**Why not reinforcement learning yet:** past matches already give the right answer, so learning from them directly needs less data. Feedback clicks, or choosing which question to ask, would be a better place for it.

### Level 2, learning new questions: rules written before any result (23 Dec 2026)

| New lens | Where it came from |
|---|---|
| `pattern`: every time, often, or sometimes? | Nishant, practice pair 2 |
| `recovery`: what makes it go away, or does it clear up by itself? | Nishant, practice pairs 1, 3 and 4 |
| `stage`: not at all, partly, or finished with a wrong result? | Nishant, practice pair 5 |
| `kind`: looks wrong, behaves wrong, crashes, slow? | The model, from search mistakes |
| `scope`: one item, some, or everything? | The model, from search mistakes |

The model saw one mistake from each of 15 causes and gave 14 questions. Most only restated the bug; two were general enough to keep, chosen by reading them. It also suggested "how consistently does it happen?" three times, but the prompt had already named that question, so this does not confirm Nishant's lens independently.

A new lens is added only if it improves held-out scores by 0.02 on the training causes. Choosing and weighting are repeated without the causes being scored. The clean figure uses only causes that inspired no question. A new lens is called helpful only if its 95% range there is above zero; with about half the causes, only a large effect could show.

### Third result: two steps, learned weights, new lenses (development cases, 23 Dec 2026)

True match in first place, 113 cases:

| | All | Title overlap below 0.2 | 0.2 and up |
|---|---|---|---|
| Search | 0.47 | 0.23 | 0.76 |
| **Control (summary), learned** | **0.56** | 0.35 | 0.80 |
| Control, equal weights | 0.58 | 0.39 | 0.80 |
| Two lenses, learned | 0.50 | 0.31 | 0.75 |
| All six lenses, learned | 0.50 | 0.31 | 0.73 |
| All six lenses, equal weights | 0.55 | 0.40 | 0.73 |

- **Main comparison:** all lenses minus control, -0.06 (95% range -0.14 to +0.02). By the rule set beforehand, the lenses are not shown to help.
- **Control minus search:** +0.09 (+0.04 to +0.14). The first clear gain over search. It comes from summaries plus a model score, not from lenses.
- **Two lenses or six:** no visible difference (-0.01, -0.07 to +0.05).
- **Level 1, learned weights:** no better than equal weights (-0.05, -0.11 to +0.01 for all lenses). The curve is flat after about 5 causes for the control. Its rise from 0 to 5 is mostly from using the extra clues at all, since 0 means search only.
- **Level 2, new lenses:** none of the five was chosen in any of 10 rounds. Quotes supported `pattern` for 282 of 628 reports, `stage` for 264 and `recovery` for only 44; `not_when` was filled for 35. Reporters rarely give these facts, and the 7B model still guesses.

These are practice cases, used many times, so the gain must be confirmed once on the locked causes.

### Blind Claude test: rules written before any result (23 Dec 2026)

**Question:** is the small local model the bottleneck, or do the reports lack the information? Claude Opus 5.6 judges the same 89 development cases where the match is in search's top 10. The other 24 count as misses, so the ceiling is 0.79.

- **F, full text:** Claude reads the reports, cut to the same 1,500 characters the local model read.
- **G, summaries:** Claude reads only the local model's one-sentence summaries. F against G shows what the summaries lose.
- **Blinding:** fresh helpers see made-up case names and shuffled candidates. Issue numbers and links are removed. They are told to open only their own file; their tool use is checked afterwards.
- **Measure:** true match in first place over all 113 cases, one pick per case, one attempt, resampling whole causes.
- **Main comparison:** F minus the learned summary control (0.56). Claude is called better only if the 95% range is above zero. G against the control is secondary.
- **Reading it:** if F wins, a stronger reader can find more, so better questions have room to help. If not, this test gives no support for building them.
- **Limits:** Claude may remember these public issues. Several cases share one incident and a helper judges several cases, so they are not fully independent. F changes both the model and the method.

### Fourth result: blind Claude test (development cases, 23 Dec 2026)

True match in first place, 113 cases, ceiling 0.79:

| | All | Title overlap below 0.2 | 0.2 and up |
|---|---|---|---|
| Search | 0.47 | 0.23 | 0.76 |
| Control (local summaries), learned | 0.56 | 0.35 | 0.80 |
| G, Claude on the local summaries | 0.63 | 0.53 | 0.75 |
| **F, Claude on the full text** | **0.69** | 0.52 | 0.90 |

- **Main comparison:** F minus control, +0.13 (95% range +0.05 to +0.24). By the rule set beforehand, Claude is better.
- **G minus control:** +0.07 (-0.02 to +0.17), not clear. **F minus G:** +0.06 (0.00 to +0.14), borderline.
- **What is left:** of F's 35 misses, 24 are matches search never put in the top 10 and 11 are wrong picks. In 8 of the 11 the true match was Claude's second choice, so one perfect follow-up question could add at most about 7 points for this judge.
- **Not shown:** that lenses or follow-up questions help. Claude did this by direct reading.

**Checks.** Every helper made one read, of its own case file. Two also used a temporary file to format answers. **Flaw in the setup:** some batches held reports from one incident, or reused a report across cases, which can hint at answers. In the 69 F cases with neither, Claude scored 0.88 against 0.67, so the lead does not come from this. That check was chosen after a helper reported the flaw. Claude may still remember these public issues. Reproduce with `scripts/blind_claude.py` and `scripts/check_blind.py`.

### Two additions made for the paper (23 Dec 2026)

- **Toy room** (`scripts/room.py`): 20,000 pages, a hidden chain of six. Labels for what a page does, searched from both ends, solve 86% of rooms after reading 2%; sorting by topic solves none by then. It follows from the assumed label accuracy and is not evidence about real text.
- **When to call the stronger model** (`scripts/cascade.py`, exploratory): sending the local method's closest calls to Claude does no better than sending random cases (mean lift +0.001). The score gap is not a usable measure of doubt.

The paper is `paper/samecause-ieee.pdf` (IEEE style, `paper/build_ieee.py`). Its charts and numbers are drawn from the saved results.

### Audit before training (23 Dec 2026)

We tried to break the earlier results before building on them.

| Check | Result |
|---|---|
| Does "not a duplicate of" count as a duplicate? | One of 113 practice links says "not sure if duplicate". 10 rest only on hedged wording such as "maybe" |
| Do practice and locked causes join through an older issue? | No, neither directly nor through chains in the 2020 data |
| Are true matches missing from the answers? | Yes, in 3 practice cases, because the link runs through an older issue. Counting them moves search from 46.9% to 47.8% in first place and from 78.8% to 79.6% in the top 10 |
| Does PyTorch give the same vectors as Ollama? | Yes, cosine 1.0000 on 256 reports |
| Did people confirm the "bot-only" links in some other way? | Partly. Section 2 is corrected: the reports were marked as duplicates, but only the bot named the match |
| Do the 10 links with only hedged wording change the picture? | No. Without them 103 cases remain, every system gains 1 to 2 points and the order is the same |

The answers are left as they were, so all scores stay comparable.

### Training the search model: rules written before any result (23 Dec 2026)

**Question:** search drops the true match in 24 of 113 practice cases. Can it learn from past duplicates to drop fewer?

- **Training data:** 607 causes (1,752 reports) from January to September 2020. Only links people stated by the end of 2020 count; bot links are left out.
- **No leaks:** a cause is removed if any chain of links joins it to a 2021 report (72 removed). `scripts/plan_training.py` checks this.
- **Choosing settings:** 194 cases from October to December 2020, never used for training. The practice cases are not used to choose anything.
- **Candidates:** the current model (`nomic-embed-text-v1.5`) untouched; a linear layer on top of it; and its top 4 of 12 layers trained at a learning rate of 2e-5 or 5e-5, for 2 or 4 passes.
- **Choice:** best Recall@10 on validation, ties broken by mean reciprocal rank. If the untouched model wins, we say so and stop.
- **Main comparison:** Recall@10 on the 113 practice cases, chosen model minus current search (0.788), one run, resampling whole causes. It is called better only if the 95% range is above zero.
- **Also reported:** first place and top 50; low and high title overlap; matches recovered and matches newly lost; the same model untrained at the same 512-token limit; three random seeds; and first place after the summary step reorders the new top 10.
- **Limits:** 113 cases can only show a fairly large effect. The locked causes stay locked.

**Added after the first validation score, before any practice score (23 Dec 2026).** Two passes at 2e-5 moved validation Recall@10 from 0.794 to 0.814. About 600 causes is little to learn from, so one more candidate joins the list: the same training on causes from January 2018 to September 2020, two passes at 2e-5, with the same leak rules. The choice is still made on validation alone.

### Fifth result: a trained search model (23 Dec 2026)

**Validation, 194 cases from October to December 2020:**

| Candidate | First | Top 10 | Top 50 | MRR |
|---|---|---|---|---|
| Untouched | 0.459 | 0.794 | 0.897 | 0.570 |
| Linear layer | 0.433 | 0.763 | 0.871 | 0.550 |
| Top 4 layers, 2e-5, 2 passes | 0.454 | 0.814 | 0.923 | 0.583 |
| Top 4 layers, 2e-5, 4 passes | 0.454 | 0.814 | 0.923 | 0.586 |
| Top 4 layers, 5e-5, 2 passes | 0.459 | 0.809 | 0.928 | 0.587 |
| Top 4 layers, 5e-5, 4 passes | 0.479 | 0.804 | 0.918 | 0.595 |
| **Top 4 layers, 2e-5, 2 passes, 2018 to 2020** | 0.464 | **0.825** | 0.923 | 0.589 |

The last one was chosen by the rule. It learned from 2,720 causes (8,044 reports), with 114 causes removed because they touch 2021.

**Practice, 113 cases, one run:**

| | Current search | Untouched, 512 tokens | Trained | Trained minus current |
|---|---|---|---|---|
| First place | 0.469 | 0.478 | 0.540 | +0.071 (95% range +0.018 to +0.129) |
| **Top 10 (main)** | 0.788 | 0.779 | **0.823** | **+0.035 (+0.009 to +0.071)** |
| Top 50 | 0.876 | 0.876 | 0.903 | +0.027 (-0.017 to +0.065) |

- **By the rule set beforehand, the trained model is better.** It brings 4 of the 24 missing matches into the top 10 and loses none.
- **Keep the size in view.** Four cases is a small number, and validation agrees on the direction and size (+0.031, +0.005 to +0.062).
- **The first-place gain needs care.** It is +0.071 here but only +0.005 on validation, so it may be partly luck.
- **Hard cases stay hard.** With little shared wording, the top 10 rises only from 0.645 to 0.677.
- **More passes did not help.** Four were no better than two, and a higher rate was no better. The longer history scored best in this table, but its third seed (0.809, below) is under the 2020-only run (0.814), so its benefit is not clear.

**Three random seeds.** The published model is seed 0, fixed before the repeats ran.

| Seed | Practice first | Practice top 10 | Practice top 50 | Validation first | Validation top 10 |
|---|---|---|---|---|---|
| Untouched | 0.469 | 0.788 | 0.876 | 0.459 | 0.794 |
| **0 (published)** | 0.540 | 0.823 | 0.903 | 0.464 | 0.825 |
| 1 | 0.531 | 0.823 | 0.920 | 0.469 | 0.825 |
| 2 | 0.531 | 0.823 | 0.920 | 0.474 | 0.809 |

Every seed recovers the same 4 practice cases in the top 10 and loses none. On validation the top-10 gain is +0.031, +0.031 and +0.015. The untouched practice row is the current search, as in the main comparison.

**The whole pipeline.** With the summary step reordering the new top 10:

| | First place | Time per report |
|---|---|---|
| Old search, then summary | 0.558 | about 20 s |
| Trained search alone | 0.540 | 0.03 s |
| Trained search, then summary | 0.566 | about 20 s |

- Trained pipeline minus old pipeline: +0.009 (-0.055 to +0.081). **No clear gain once the summary step runs.**
- Summary step minus trained search alone: +0.027 (0.000 to +0.066). It costs about 650 times as much time.
- So the trained search is the sensible default, and the 7B step is optional.

Times are medians from `scripts/speed.py` on an M2 laptop that was also running other programs: 29 ms to turn a report into a vector, 0.5 ms to compare it with 5,740 others, 4.5 s to summarise a report and 15 s to score ten.

## 7. Structure

    ingest -> audit -> percept -> index -> retrieve -> verify -> report
                          \_________ eval harness _________/

Each arrow is a typed record saved to disk with its model and prompt version, so any stage can be rerun or replaced alone.

## 8. Order

1. **First version:** audited pairs, systems A to E, results table, failure analysis.
2. **Next:** verifier, `UNSURE`, small demo, quality tests that block regressions.
3. **Later:** choosing the best question; learning from human corrections; publishing the labelled set as issue IDs, labels and a fetch script.

## 9. Open

- GitBugs' README states CC BY 4.0, but GitHub detects no licence file. Credit it, and do not republish issue text.
- Percepts for the whole pool may be too slow locally. If so, systems D and E only re-rank the top 50 from C, and both get the same candidates.
- Which model writes the percepts. The local one would need about 16 hours for the whole pool, so re-ranking the top 50 or a hosted model is likely.
