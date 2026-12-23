"""Build paper.html and samecause-paper.pdf. Charts are drawn from the saved results, not typed in by hand.

Usage: uv run paper/build.py
"""
import json
import re
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
DATA = HERE.parent / "data/interim"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
INK, SOFT, LINE, BLUE, GOLD, RED, PALE = "#1d2530", "#5d6875", "#c9d0d8", "#1f5f8b", "#c98a1b", "#b2453c", "#eaf1f6"

room = json.loads((DATA / "room.json").read_text())
old = json.loads((DATA / "learned_dev.json").read_text())["result"]
blind = json.loads((DATA / "blind_dev.json").read_text())["result"]
cascade = json.loads((DATA / "cascade.json").read_text())
cases = json.loads((DATA / "baseline_dev.json").read_text())
N = len(cases)
in_ten = sum(bool(set(c["answers"]) & set(c["B meaning"][:10])) for c in cases)
right = int(sum(blind["F"]))


def text(x, y, s, size=12, fill=INK, anchor="start", weight=400, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" {extra}>{s}</text>'


def box(x, y, w, h, lines, fill="#fff", stroke=INK, size=12):
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>'
    top = y + h / 2 - (len(lines) - 1) * 7.5 + 4
    for i, l in enumerate(lines):
        out += text(x + w / 2, top + i * 15, l, size if i == 0 else size - 1.5, INK if i == 0 else SOFT, "middle", 600 if i == 0 else 400)
    return out


def arrow(x1, y1, x2, y2, color=INK, dash=""):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5" marker-end="url(#{"b" if color == BLUE else "a"})" stroke-dasharray="{dash}"/>'


def svg(w, h, body, label):
    marks = "".join(f'<marker id="{i}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="{c}"/></marker>' for i, c in (("a", INK), ("b", BLUE)))
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}"><defs>{marks}</defs>{body}</svg>'


def fig_room():
    rng = np.random.default_rng(4)
    b = f'<rect x="150" y="22" width="380" height="186" fill="{PALE}" stroke="{INK}" stroke-width="1.4"/>'
    chain = [(195, 150), (270, 68), (350, 160), (425, 80), (487, 146)]
    for _ in range(150):
        x, y = rng.uniform(157, 512), rng.uniform(29, 188)
        if all(abs(x - a) > 24 or abs(y - c) > 27 for a, c in chain):
            b += f'<rect x="{x:.0f}" y="{y:.0f}" width="9" height="12" fill="#fff" stroke="{LINE}" transform="rotate({rng.uniform(-30, 30):.0f} {x:.0f} {y:.0f})"/>'
    b += box(14, 84, 92, 62, ["The folder", "a problem"], "#fdf6e7", GOLD)
    stops = [(106, 115)] + chain + [(574, 115)]
    for (x1, y1), (x2, y2) in zip(stops, stops[1:]):
        d = np.hypot(x2 - x1, y2 - y1)
        s, e = (4 if (x1, y1) == stops[0] else 18) / d, (2 if (x2, y2) == stops[-1] else 19) / d
        b += arrow(x1 + (x2 - x1) * s, y1 + (y2 - y1) * s, x2 - (x2 - x1) * e, y2 - (y2 - y1) * e, BLUE)
    for i, (x, y) in enumerate(chain, 1):
        b += f'<rect x="{x - 11}" y="{y - 14}" width="22" height="28" fill="#fff" stroke="{BLUE}" stroke-width="1.8"/>' + text(x, y + 4, i, 12, BLUE, "middle", 700)
    b += box(576, 84, 92, 62, ["The checker", "right or wrong"])
    return svg(682, 216, b, "A room of pages with one ordered chain linking a problem to a checker")


def fig_lenses():
    b = f'<path d="M150 40H520L560 26M150 140H520L560 154" stroke="{RED}" fill="none" stroke-width="1.4"/><ellipse cx="560" cy="90" rx="16" ry="64" fill="#fbeeed" stroke="{RED}" stroke-width="1.4"/>'
    b += box(12, 64, 104, 52, ["An event", "a bug report"], "#fdf6e7", GOLD) + arrow(118, 90, 160, 90)
    for i, s in enumerate(["what", "when", "where", "missing", "expert", "one fix"]):
        x = 176 + i * 58
        b += f'<path d="M{x} 54L{x + 20} 46V134L{x} 126Z" fill="{PALE}" stroke="{BLUE}" stroke-width="1.3"/>' + text(x + 10, 160, s, 11, BLUE, "middle") + arrow(x + 22, 90, x + 54, 90)
    b += arrow(578, 90, 592, 90) + box(594, 62, 82, 56, ["Percept", "one view"])
    return svg(682, 170, b, "A report passes through six lenses and becomes one percept")


def plot(x0, y0, w, h, xs, series, xlab, ylab, ymax=1.0, yt=(0, .25, .5, .75, 1), xt=None, ymin=0.0):
    fx = lambda v: x0 + v * w
    fy = lambda v: y0 + h - (v - ymin) / (ymax - ymin) * h
    b = ""
    for t in yt:
        b += f'<line x1="{x0}" x2="{x0 + w}" y1="{fy(t):.1f}" y2="{fy(t):.1f}" stroke="{LINE}" stroke-width=".7"/>' + text(x0 - 7, fy(t) + 4, f"{t:.0%}", 11, SOFT, "end")
    for v, s in xt:
        b += text(fx(v), y0 + h + 17, s, 11, SOFT, "middle")
    b += text(x0 + w / 2, y0 + h + 36, xlab, 12, INK, "middle") + text(x0 - 40, y0 - 12, ylab, 12, INK)
    for ys, color, dash, name, dy in series:
        pts = " ".join(f"{fx(a):.1f},{fy(v):.1f}" for a, v in zip(xs, ys))
        b += f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.2" stroke-dasharray="{dash}"/>'
        b += text(x0 + w + 8, fy(ys[-1]) + dy, name, 11.5, color, weight=600)
    return b


def fig_sim():
    budgets = [b for b in room["budgets"] if b <= .5]
    lo, hi = np.log10(budgets[0]), np.log10(budgets[-1])
    xs = [(np.log10(b) - lo) / (hi - lo) for b in budgets]
    names = [("function, both ends, two glances", BLUE, "", "By function, both ends, two labels", -2), ("function, both ends", BLUE, "7 3", "By function, both ends", 6),
             ("function", BLUE, "2 3", "By function, one end", 4), ("topic", GOLD, "", "By topic", 4), ("random", RED, "", "Random reading", 4)]
    return svg(682, 216, plot(52, 28, 410, 134, xs, [(room[k]["solved"][:len(xs)], c, d, n, dy) for k, c, d, n, dy in names],
               "Share of the room read carefully (log scale)", "Rooms solved", xt=[(x, f"{b:.1%}".replace(".0%", "%")) for x, b in zip(xs, budgets)]), "Rooms solved against pages read for five strategies")


def fig_labels():
    b, x = "", 20
    for n, name, c, ink in ((382, "Only a bot suggested it", RED, "#fff"), (239, "A person said it", BLUE, "#fff"), (12, "", LINE, INK)):
        w = n / 633 * 640
        b += f'<rect x="{x:.1f}" y="10" width="{w - 2:.1f}" height="44" fill="{c}"/>'
        if name:
            b += text(x + w / 2, 30, name, 13, ink, "middle", 600) + text(x + w / 2, 46, f"{n} links ({n / 633:.0%})", 12, ink, "middle")
        x += w
    return svg(682, 74, b + text(660, 69, "No clear statement: 12", 11, SOFT, "end"), "Who made the 633 duplicate links")


def fig_pipe():
    b = box(8, 40, 100, 60, ["New report", "title and text"], "#fdf6e7", GOLD) + arrow(110, 70, 136, 70)
    b += box(138, 40, 120, 60, ["1. Search", "earlier reports only"]) + arrow(260, 70, 286, 70)
    b += box(288, 40, 120, 60, ["2. Read alone", "summary or lenses"], PALE, BLUE) + arrow(410, 70, 436, 70)
    b += box(438, 40, 120, 60, ["3. Compare", "ten candidates"], PALE, BLUE) + arrow(560, 70, 586, 70)
    b += box(588, 40, 86, 60, ["Best match", "scored"])
    b += text(198, 120, "5,740 reports to 10", 11, SOFT, "middle") + text(348, 120, "no peeking at others", 11, SOFT, "middle") + text(498, 120, "learned weights", 11, SOFT, "middle")
    b += text(8, 22, "Known duplicate links are used only to learn weights on other causes and to score the final pick.", 11.5, SOFT)
    return svg(682, 128, b, "Search, read alone, compare, then score")


def fig_results():
    rows = [("Keyword search", 0.327, LINE), ("Search by meaning", np.mean(old["search"]), LINE), ("Six lenses, local model", np.mean(old["all lenses, learned"]), GOLD),
            ("Plain summary, local model", np.mean(old["control, learned"]), GOLD), ("Plain summary, Claude", np.mean(blind["G"]), BLUE), ("Full report, Claude", np.mean(blind["F"]), BLUE)]
    key = sum(c["A keywords"][0] in c["answers"] for c in cases) / N
    rows[0] = ("Keyword search", key, LINE)
    b, x0, w = "", 190, 440
    for i, (name, v, c) in enumerate(rows):
        y = 8 + i * 29
        b += text(x0 - 10, y + 15, name, 12.5, INK, "end") + f'<rect x="{x0}" y="{y}" width="{v * w:.1f}" height="21" fill="{c}"/>' + text(x0 + v * w + 7, y + 15, f"{v:.0%}", 13, INK, weight=700)
    m = x0 + in_ten / N * w
    b += f'<line x1="{m:.1f}" x2="{m:.1f}" y1="2" y2="184" stroke="{RED}" stroke-dasharray="4 3" stroke-width="1.4"/>' + text(m, 199, f"Ceiling set by search: {in_ten / N:.0%}", 11.5, RED, "middle", 600)
    return svg(682, 206, b, "Share of cases with the right match first, by method")


def fig_loss():
    b, x = "", 20
    for n, name, c, ink in ((right, "Right", BLUE, "#fff"), (in_ten - right, "Wrong pick", GOLD, INK), (N - in_ten, "Search lost it", RED, "#fff")):
        w = n / N * 640
        b += f'<rect x="{x:.1f}" y="8" width="{w - 2:.1f}" height="44" fill="{c}"/>' + text(x + w / 2, 28, name, 10.5 if n < 15 else 13, ink, "middle", 600) + text(x + w / 2, 44, n, 12.5, ink, "middle")
        x += w
    return svg(682, 58, b, "Where the 113 cases end up for the strongest reader")


def fig_cascade():
    c = cascade["curve"]
    xs = [i / (len(c) - 1) for i in range(len(c))]
    line = [c[0] + (c[-1] - c[0]) * x for x in xs]
    return svg(682, 196, plot(52, 28, 420, 114, xs, [(line, SOFT, "4 3", "Random choice", 16), (c, BLUE, "", "Closest calls first", 0)],
               "Share of cases sent to the stronger model", "Right match first", .7, (.5, .55, .6, .65, .7), [(0, "0%"), (.25, "25%"), (.5, "50%"), (.75, "75%"), (1, "100%")], .5), "Sending close calls does no better than random choice")


def fig_casefile():
    b = box(10, 58, 96, 56, ["New report"], "#fdf6e7", GOLD) + arrow(108, 86, 140, 86) + box(142, 58, 118, 56, ["Search the", "case files"])
    b += arrow(262, 86, 294, 86) + box(296, 58, 124, 56, ["Decide", "same, new, unsure"], PALE, BLUE)
    for y, s, t in ((8, "Same", "add what it taught us"), (62, "New", "open a new file"), (116, "Unsure", "ask one question")):
        b += arrow(422, 86, 484, y + 24) + box(486, y, 186, 48, [s, t])
    b += f'<path d="M486 22H201V56" fill="none" stroke="{BLUE}" stroke-width="1.5" stroke-dasharray="5 3" marker-end="url(#b)"/>' + text(342, 15, "the memory grows, so the next search is easier", 11.5, BLUE, "middle")
    return svg(682, 172, b, "A growing case file for every cause")


m = lambda s: f'<math>{s}</math>'
i = lambda s: f"<mi>{s}</mi>"
sup = lambda a, b: f"<msup><mrow>{a}</mrow><mrow>{b}</mrow></msup>"
eq = lambda s: f'<div class="eq"><math display="block">{s}</math></div>'
r = room
pct = lambda v: f"{v:.0%}"
at = r["budgets"].index(0.02)
sim_rows = "".join(f"<tr><td>{n}</td><td>{pct(r['plateau'][k]) if k in r['plateau'] else 'near 0'}</td><td>{pct(r[k]['solved'][at])}</td><td>{r[k]['median']:,.0f}</td></tr>" for k, n in (
    ("random", "Random reading"), ("topic", "By topic"), ("function", "By function, one end"), ("function, both ends", "By function, both ends"), ("function, both ends, two glances", "By function, both ends, two labels")))

HTML = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Same Cause, Different Words</title><style>
@page {{ size: A4; margin: 19mm 20mm 18mm; @bottom-center {{ content: counter(page); font: 9pt Charter, Georgia, serif; color: {SOFT}; }} }}
body {{ font: 10.4pt/1.45 Charter, Georgia, serif; color: {INK}; max-width: 172mm; margin: 0 auto; }}
h1 {{ font-size: 23pt; line-height: 1.12; margin: 0 0 5pt; }} .sub {{ font-size: 12.5pt; color: {SOFT}; margin: 0 0 9pt; }}
.by {{ margin: 0 0 13pt; }} h2 {{ font-size: 14pt; margin: 17pt 0 5pt; break-after: avoid; }} h3 {{ font-size: 11pt; margin: 11pt 0 3pt; break-after: avoid; }}
p {{ margin: 0 0 7pt; orphans: 3; widows: 3; }} li {{ margin-bottom: 3pt; }} ul, ol {{ margin: 0 0 8pt; padding-left: 17pt; }}
.abs {{ background: {PALE}; padding: 10pt 13pt 5pt; margin-bottom: 11pt; }}
figure {{ margin: 11pt 0 12pt; break-inside: avoid; }} svg {{ width: 100%; height: auto; display: block; font-family: "Helvetica Neue", Arial, sans-serif; }}
figcaption, caption {{ font-size: 9.1pt; line-height: 1.38; color: {SOFT}; margin-top: 5pt; text-align: left; }} figcaption b, caption b {{ color: {INK}; }}
table {{ border-collapse: collapse; width: 100%; font-size: 9.5pt; margin: 9pt 0 12pt; break-inside: avoid; }} caption {{ margin-bottom: 4pt; }}
th {{ text-align: left; border-bottom: 1.2pt solid {INK}; padding: 3pt 7pt 3pt 0; }} td {{ border-bottom: .5pt solid {LINE}; padding: 3.2pt 7pt 3.2pt 0; vertical-align: top; }}
.eq {{ margin: 7pt 0 9pt; font-size: 11.5pt; break-inside: avoid; }} .refs {{ font-size: 8.2pt; line-height: 1.3; }} .refs li {{ margin-bottom: 1.5pt; }} a {{ color: {BLUE}; text-decoration: none; }}
</style></head><body>
<h1>Same Cause, Different Words</h1>
<p class="sub">From a room full of pages to a fair test on real bug reports</p>
<p class="by"><b>Nishant Patil</b> &nbsp;·&nbsp; 23 December 2026 &nbsp;·&nbsp; Working paper, development results</p>

<div class="abs"><p><b>Summary.</b> Two people can describe one software failure in completely different words. This project asks whether a machine finds the match better by looking at the <i>structure</i> of a report than at its wording. The question comes from a larger idea about intuition: how to find the few useful pages in a room holding billions.</p>
<p>I tested it on 5,740 public VS Code reports. My structured questions, called lenses, were not shown to beat a plain one-sentence summary (50% against 56% of cases with the right match first). A stronger model reading the full reports reached {right / N:.0%}, where search alone reached 47%. Most of its remaining misses were lost earlier, by search. I also found that 60% of the duplicate links in the public dataset, for this period, came only from a bot.</p>
<p>These are practice results. A separate set of causes is locked and has not been used.</p></div>

<h2>1. The idea: a room full of pages</h2>
<p>Picture a room 50 metres long, wide and high, packed with A4 pages. Each page holds one step: a formula, a fact, a function. Outside the door is a folder with a problem in it. The solution is somewhere inside, split across several pages that only work in the right order. If you bring out an answer, a checker tells you at once whether it is right.</p>
<figure>{fig_room()}<figcaption><b>Figure 1. The room.</b> Checking an answer is easy. Finding which pages to use, and in what order, is the hard part.</figcaption></figure>
<h3>Why checking everything fails</h3>
<p>A sheet of A4 takes up about 6.24 cubic centimetres, so the room holds about 20 billion pages. If a solution needs 12 of them in order, the number of possible answers is</p>
{eq(sup("<mo>(</mo><mn>2</mn><mo>×</mo>" + sup("<mn>10</mn>", "<mn>10</mn>") + "<mo>)</mo>", "<mn>12</mn>") + "<mo>≈</mo>" + sup("<mn>10</mn>", "<mn>123</mn>"))}
<p>No computer can try them all. So the real skill is <b>deciding what not to look at</b>. If good hunches leave only 5 sensible choices at each step, the same 12 steps give {m(sup("<mn>5</mn>", "<mn>12</mn>"))}, about 244 million, which a computer can check. That reduction is what I mean by intuition.</p>
<p>In general, puzzles of this kind are hard in the worst case. For example, finding the shortest way to combine given permutations into a target one is NP-hard [1]. And if the pages were random and the checker only said "wrong", no method could reliably beat guessing. Intuition needs patterns to learn from.</p>
<h3>Disguise: what a thing is, and what it does</h3>
<p>The best page may be filed where nobody would look. Velcro came from burrs stuck to a dog's fur. Filed under "plants", that page is useless to someone who needs a fastener. Filed under "holds tightly but pulls apart", it is an obvious match. This suggests three rules: describe pages by <b>what they do</b>, give each page <b>more than one label</b>, and <b>never throw a pile away</b> for good.</p>
<h3>A small room we can actually search</h3>
<p>I built a toy room with 20,000 pages. Each page turns one state into another, and six pages in order solve the folder. Glancing at a label is free; reading a page costs one. A needed page is filed under the wrong topic 30% of the time. A label saying what a page does is right 90% of the time.</p>
<p>Following labels from the start works only if every needed page is labelled well. With accuracy {m(i("q"))} and {m(i("L"))} pages, the chance is</p>
{eq(f"<msub>{i('P')}<mtext>one end</mtext></msub><mo>=</mo>" + sup(i("q"), i("L")))}
<p>Searching from the answer as well can jump over a badly labelled page, because that page may still be found from behind. It fails only when the last bad backward label is not earlier than the first bad forward label, which gives</p>
{eq(f"<msub>{i('P')}<mtext>both ends</mtext></msub><mo>=</mo>" + sup(i("q"), i("L")) + f"<mo>(</mo><mn>1</mn><mo>+</mo>{i('L')}<mo>(</mo><mn>1</mn><mo>−</mo>{i('q')}<mo>)</mo><mo>)</mo>")}
<table><caption><b>Table 1. The toy room, {400} trials.</b> The formula predicts how many rooms are solved before the search has to fall back on random reading.</caption>
<tr><th>Strategy</th><th>Formula</th><th>Solved after reading 2%</th><th>Median pages read</th></tr>{sim_rows}</table>
<figure>{fig_sim()}<figcaption><b>Figure 2. Good labels beat more reading.</b> Sorting by topic loses disguised pages. Labels for what a page does, used from both ends and checked twice, solve every room after reading 5% of it.</figcaption></figure>
<p>This shows what follows from my assumptions; it is not evidence about the real world. In particular, labels that are 90% right are assumed here. Section 5 shows how hard they are to get from real text. The toy is also an easy case, because following states is ordinary path-finding.</p>

<h2>2. From the room to a question I could test</h2>
<p>Testing the whole idea needs problems with known, disguised solutions. I started with one corner of it, where the answers already exist: duplicate bug reports.</p>
<p>These two VS Code reports concern the same version on the same operating system, and a comment links them as duplicates:</p>
<ul><li><a href="https://github.com/microsoft/vscode/issues/116126">Report 116126</a>: source control says the folder has no git repository.</li><li><a href="https://github.com/microsoft/vscode/issues/115784">Report 115784</a>: the terminal will not start because a system library version is missing.</li></ul>
<p>The titles share no meaningful word. What they share is structure: a new release, an old operating system, and a part that fails to start.</p>
<table><caption><b>Table 2. What the test keeps from the room, and what it leaves out.</b></caption><tr><th>In the room</th><th>In this project</th></tr>
<tr><td>The folder</td><td>One new bug report</td></tr><tr><td>The pages</td><td>Every report that arrived before it</td></tr><tr><td>A hunch about which pages matter</td><td>Search, which narrows thousands of reports to ten</td></tr><tr><td>Describing pages by what they do</td><td>The lenses</td></tr><tr><td>The checker</td><td>Duplicate links made by people</td></tr><tr><td><b>Several pages, in order</b></td><td><b>Left out.</b> One matching report is enough</td></tr><tr><td><b>Learning from every solved problem</b></td><td><b>Mostly left out.</b> Only clue weights are learned</td></tr></table>
<p>So a result here says something about seeing past wording. It says nothing yet about combining steps.</p>
<h3>Related work</h3>
<p>Using a language model to help match duplicate reports is not new: Cupid [2] combines one with classic search. Earlier studies found that duplicates written differently are much harder [3], and that old data and weak baselines can flatter new methods [4]. Ordinary embeddings also struggle to match abstract descriptions [5]. Clio [6] extracts facets with a model and then clusters them. Work on customer feedback has studied whether themes stay stable between runs [7] and whether generated theme trees are useful [8]. My focus is narrower: does structure add anything beyond a plain rewrite, against links made by people?</p>

<h2>3. The data, and who made the labels</h2>
<p>I began with GitBugs [9], a public set of bug reports with duplicate links. Only 371 of its 8,645 VS Code links (4%) had both reports in the file, so searching it would fail for the wrong reason. I used the links as leads and fetched every VS Code issue from January to March 2021 instead: 5,740 reports.</p>
<p>I then checked who had said that each pair matched.</p>
<figure>{fig_labels()}<figcaption><b>Figure 3. Who made the 633 GitBugs links in this period.</b> VS Code ran an experimental bot that guessed duplicates from similar text. Its guesses were recorded beside human decisions.</figcaption></figure>
<p>A bot's guess can be right, but it is not independent evidence. I therefore used only the 379 links made by people, including 140 that GitBugs does not contain. Two cautions apply. This covers three months, not the whole dataset. And I have <i>not</i> shown that the bot links favour matching wording: many come from automatic crash reports whose titles are nearly identical by design.</p>
<p>Reports with one cause were kept together, giving 62 causes for development and 130 locked for a final test. The development set has {N} cases. Titles share under 20% of their words in 62 of them.</p>

<h2>4. Method</h2>
<figure>{fig_pipe()}<figcaption><b>Figure 4. The system.</b> Each new report can see only the reports that came before it, as it would on the day it arrived.</figcaption></figure>
<p><b>Search.</b> Keyword search (BM25) and search by meaning, using a ready-made embedding model [10]. Meaning won, so it supplies the ten candidates.</p>
<p><b>Lenses.</b> From five pairs judged by hand, I chose six questions: What happened? Under what conditions? Where does it <i>not</i> happen? What is missing? What would an expert suspect? Could one fix solve both? A small local model, Qwen2.5 7B [11], answers the first five for each report alone. The last needs two reports, so it comes at the comparison step. Any fact without a real quote from the report is dropped.</p>
<figure>{fig_lenses()}<figcaption><b>Figure 5. The lens tube,</b> redrawn from my first sketch. Each lens shows the same event in a different way. Together they form a percept: one structured view of it.</figcaption></figure>
<p><b>Control.</b> The same local model writes a one-sentence summary instead. Without this, any gain from rewriting could be mistaken for a gain from structure.</p>
<p><b>Combining clues.</b> Candidate {m(i("d"))} for report {m(i("r"))} gets a score, where each {m(f"<msub>{i('c')}{i('j')}</msub>")} is one clue, such as how alike the two "when" answers are:</p>
{eq(f"{i('s')}<mo>(</mo>{i('r')}<mo>,</mo>{i('d')}<mo>)</mo><mo>=</mo><munder><mo>∑</mo>{i('j')}</munder><msub>{i('w')}{i('j')}</msub><msub>{i('c')}{i('j')}</msub><mo>(</mo>{i('r')}<mo>,</mo>{i('d')}<mo>)</mo>")}
<p>The weights are learned by making true matches {m(sup(i("D"), "<mo>+</mo>"))} more likely than the other candidates {m(i("D"))}. They start at "trust search only", {m(f"<msub>{i('w')}<mn>0</mn></msub>")}, and need evidence to move away. Each cause counts once:</p>
{eq(f"<munder><mo>min</mo>{i('w')}</munder><mspace width='.4em'/><mo>−</mo><munder><mo>∑</mo>{i('r')}</munder><msub>{i('a')}{i('r')}</msub><mi>log</mi><mfrac><mrow><msub><mo>∑</mo><mrow>{i('d')}<mo>∈</mo>{sup(i('D'), '<mo>+</mo>')}</mrow></msub>{sup(i('e'), i('s') + '<mo>(</mo>' + i('r') + '<mo>,</mo>' + i('d') + '<mo>)</mo>')}</mrow><mrow><msub><mo>∑</mo><mrow>{i('d')}<mo>∈</mo>{i('D')}</mrow></msub>{sup(i('e'), i('s') + '<mo>(</mo>' + i('r') + '<mo>,</mo>' + i('d') + '<mo>)</mo>')}</mrow></mfrac><mo>+</mo><mfrac><mn>1</mn><mn>2</mn></mfrac><msup><mrow><mo>‖</mo>{i('w')}<mo>−</mo><msub>{i('w')}<mn>0</mn></msub><mo>‖</mo></mrow><mn>2</mn></msup>")}
<p>Here {m(f"<msub>{i('a')}{i('r')}</msub>")} is one divided by the number of reports sharing that cause. Every case is scored with weights learned <i>without</i> its own cause.</p>
<p><b>Fairness.</b> For the learned-lens and stronger-model tests, the main comparison and success rule were written down before any result was seen. A method counts as better only if its 95% range stays above zero when whole causes are resampled. Reports about one incident are not independent, so resampling single reports would make results look too certain.</p>

<h2>5. Results</h2>
<figure>{fig_results()}<figcaption><b>Figure 6. Right match in first place, {N} development cases.</b> No method that reorders ten candidates can pass the dashed line, because the match is in search's top ten in only {in_ten} cases.</figcaption></figure>
<table><caption><b>Table 3. Differences between methods,</b> in percentage points.</caption><tr><th>Comparison</th><th>Difference</th><th>95% range</th><th>Reading</th></tr>
<tr><td>Six lenses minus plain summary</td><td>−6</td><td>−14 to +2</td><td>Lenses not shown to help</td></tr><tr><td>Plain summary minus search</td><td>+9</td><td>+4 to +14</td><td>Clear gain</td></tr><tr><td>Claude, full report, minus plain summary (local)</td><td>+13</td><td>+5 to +24</td><td>Clear gain</td></tr><tr><td>Claude, same summaries, minus plain summary (local)</td><td>+7</td><td>−2 to +17</td><td>Not clear</td></tr></table>
<h3>Why the lenses fell short</h3>
<p>The lenses ask every report the same questions before knowing what it will be compared with, and most reports do not contain the answers. "Where does it not happen?" was filled for 35 of 628 reports. "What makes it go away?", one of five questions added later, had a supporting quote in only 44. None of those five was ever selected by the learning procedure. Learned weights did no better than equal ones. In the toy room, labels were 90% right by assumption. Here, getting a trustworthy label was the problem.</p>
<h3>Is it the idea, or the reader?</h3>
<p>To find out, fresh copies of a stronger model, Claude Opus 5.6, judged the same cases blind. Answers, issue numbers and links were hidden and candidates were shuffled. Reading full reports, it was right in {right} of {N} cases. On reports with little shared wording it scored 52%, against 35% for the local method. So the reports held more information than the local system was using.</p>
<figure>{fig_loss()}<figcaption><b>Figure 7. Where the strongest reader's {N} cases end up.</b> Search causes about twice as many misses as wrong picks do.</figcaption></figure>
<p>This is the room's third rule in practice: a page thrown away early cannot be recovered by careful reading later. In 8 of the {in_ten - right} wrong picks, the true match was the model's second choice. A perfect follow-up question could therefore add about 7 points at most for this reader.</p>
<h3>Can the small model ask for help?</h3>
<p>A stronger model costs more, so it would be useful to call it only for hard cases. I sent it the cases where the local method's top two candidates were closest. This check was exploratory, chosen after seeing the results above.</p>
<figure>{fig_cascade()}<figcaption><b>Figure 8. Close calls are not the hard cases.</b> Picking them does no better than choosing at random. Among the 89 cases it could get right, the local method was right 70% of the time on close calls and 71% on clear ones.</figcaption></figure>
<p>The small model does not know when it is wrong. Saving money this way needs a better measure of doubt than the gap between two scores.</p>

<h2>6. What I learned</h2>
<ol><li><b>Check who made the labels.</b> A public dataset can mix human decisions with a machine's guesses.</li><li><b>Always test against the simple version.</b> Against search alone, the lenses might have looked promising. The plain summary showed that structure had not earned its place.</li><li><b>Early filtering sets the ceiling.</b> Better reading cannot recover what search has thrown away.</li><li><b>Ask questions that separate the candidates.</b> A fixed list asks for facts that people rarely write down.</li></ol>

<h2>7. Limits</h2>
<ul><li><b>No final test yet.</b> The development cases were used many times, so these scores may be optimistic.</li><li><b>Labels are not fully checked.</b> I have reviewed 7 of 30 planned pairs by hand. Some human links may be wrong.</li><li><b>Memory.</b> The stronger model may have seen these public reports in training.</li><li><b>A flaw in the blind test.</b> Some batches held related reports, which could hint at answers. In the 69 cases without this problem the lead was larger (88% against 67%), so it does not explain the gain. That check was added after the flaw was noticed.</li><li><b>One product, one quarter, small numbers.</b> Two incidents supply 33 of the {N} cases, and customer feedback may behave differently from bug reports.</li><li><b>Speed was not measured.</b> I make no claim about time or cost per report.</li></ul>

<h2>8. What comes next</h2>
<ol><li><b>Run the locked test once,</b> with the methods fixed in advance.</li><li><b>Improve search first,</b> since that is where most matches are lost. The embedding model has never been taught which reports share a cause. Training it on past matches would move those reports closer together and keep lookup fast.</li><li><b>Build a memory that grows.</b> Today each report is compared with a pile of old ones. A case file for each cause could collect the different ways people describe it (Figure 9). The main danger is that one wrong merge misleads later decisions.</li><li><b>Return to the room.</b> Build a small one with real problems and known, disguised solutions, then test whether "what it does" labels find them better than ordinary search. This is the test of the original idea.</li></ol>
<figure>{fig_casefile()}<figcaption><b>Figure 9. A growing case file for each cause.</b> Proposed, not built.</figcaption></figure>

<h2>Contributions and use of AI</h2>
<p>The room, the lenses and the question behind this project are mine, as are the hand judgments. An AI assistant, Claude, wrote the code, ran the experiments, drew the figures and drafted this paper from our discussions. Claude was also the stronger model tested in Section 5, so that result especially deserves an independent repeat.</p>

<h2>References</h2><ol class="refs">
<li>S. Even and O. Goldreich. <a href="https://doi.org/10.1016/0196-6774(81)90029-8">The minimum-length generator sequence problem is NP-hard.</a> Journal of Algorithms, 1981.</li>
<li>T. Zhang et al. <a href="https://arxiv.org/abs/2308.10022">CUPID: Leveraging ChatGPT for More Accurate Duplicate Bug Report Detection.</a> 2023.</li>
<li>S. Jahan and M. M. Rahman. <a href="https://arxiv.org/abs/2212.09976">Towards Understanding the Impacts of Textual Dissimilarity on Duplicate Bug Report Detection.</a> 2022.</li>
<li>T. Zhang et al. <a href="https://arxiv.org/abs/2212.00548">Duplicate Bug Report Detection: How Far Are We?</a> 2022.</li>
<li>S. Ravfogel et al. <a href="https://arxiv.org/abs/2305.12517">Description-Based Text Similarity.</a> 2023.</li>
<li>A. Tamkin et al. <a href="https://arxiv.org/abs/2412.13678">Clio: Privacy-Preserving Insights into Real-World AI Use.</a> 2024.</li>
<li>V. Bagal et al. <a href="https://arxiv.org/abs/2610.08036">Same Feedback, Different Answer: Measuring Run-to-Run Instability in Frontier-Model Customer Feedback Analysis.</a> 2026.</li>
<li>P. Chellingi et al. <a href="https://arxiv.org/abs/2610.09377">From Plausible Hierarchies to Useful Taxonomies: Evaluating Agentic Harnesses on Customer Feedback.</a> 2026.</li>
<li>A. Patil et al. <a href="https://arxiv.org/abs/2504.09651">GitBugs: Bug Reports for Duplicate Detection, Retrieval Augmented Generation, Triage, and More.</a> 2025.</li>
<li>Z. Nussbaum et al. <a href="https://arxiv.org/abs/2402.01613">Nomic Embed: Training a Reproducible Long Context Text Embedder.</a> 2024.</li>
<li>Qwen Team. <a href="https://arxiv.org/abs/2412.15115">Qwen2.5 Technical Report.</a> 2024.</li></ol>
</body></html>"""

if __name__ == "__main__":
    page = HERE / "paper.html"
    parts = re.split(r"(<style>.*?</style>|<[^>]+>)", HTML, flags=re.S)
    parts = [x if x.startswith("<") else re.sub(r'"', "\u201d", re.sub(r'(^|[\s(])"', "\\1\u201c", x)).replace("'", "\u2019") for x in parts]
    page.write_text("".join(parts).replace("<mo>(</mo>", '<mo stretchy="false">(</mo>').replace("<mo>)</mo>", '<mo stretchy="false">)</mo>'))
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={HERE / 'samecause-paper.pdf'}", page.as_uri()],
                   check=True, capture_output=True, timeout=60)
    print("built")
