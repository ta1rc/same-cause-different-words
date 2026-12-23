"""Build the IEEE-style version: ieee.html and samecause-ieee.pdf. Numbers come from the saved results.

Usage: uv run paper/build_ieee.py
"""
import json
import re
import subprocess
from pathlib import Path

import numpy as np

from build import CHROME, DATA, HERE, arrow, svg, text

TITLE = "Same Cause, Different Words: Structured Prompts and Trained Retrieval for Duplicate Bug Reports"
AUTHOR = "Nishant Patil"
DARK, MID, LIGHT, PALE, GRID = "#1b3a57", "#6f8ba3", "#c3cfd9", "#eef2f5", "#d5d9dd"

room = json.loads((DATA / "room.json").read_text())
old = {k: np.array(v) for k, v in json.loads((DATA / "learned_dev.json").read_text())["result"].items()}
blind = {k: np.array(v) for k, v in json.loads((DATA / "blind_dev.json").read_text())["result"].items()}
curve = json.loads((DATA / "cascade.json").read_text())["curve"]
cases = json.loads((DATA / "baseline_dev.json").read_text())
pairs_done = len(json.loads((DATA / "audit_answers.json").read_text()))
N = len(cases)
low = np.array([c["overlap"] for c in cases]) < .2
group = np.array([c["group"] for c in cases])
groups = np.unique(group)
size = np.array([(group == g).sum() for g in groups])
pick = np.random.default_rng(0).integers(0, len(groups), (5000, len(groups)))


def top(system, k):
    return np.array([float(bool(set(c["answers"]) & set(c[system][:k]))) for c in cases])


def gap(a, b):
    """Difference in points with a 95% interval, resampling whole causes."""
    d = np.array([(a - b)[group == g].sum() for g in groups])
    lo, hi = np.percentile(d[pick].sum(1) / size[pick].sum(1), [2.5, 97.5]) * 100
    sign = lambda v: f"{'+' if round(v, 1) > 0 else '−' if round(v, 1) < 0 else ''}{abs(v):.1f}"
    return f"<td>{sign(d.sum() / size.sum() * 100)}</td><td>[{sign(lo)}, {sign(hi)}]</td>"


search, control, lenses, G, F = old["search"], old["control, learned"], old["all lenses, learned"], blind["G"], blind["F"]
assert (search == top("B meaning", 1)).all()
found = top("B meaning", 10)
tuned_place = json.loads((DATA / "search_tuned.json").read_text())["place"]
trained = {k: np.array([float(p is not None and p <= k) for p in tuned_place]) for k in (1, 10, 50)}
whole = np.array(json.loads((DATA / "rerank_tuned.json").read_text())["first"])
back = int((trained[10] > found).sum()), int((trained[10] < found).sum())
in_ten = int(found.sum())


def small(x, y, w, h, lines, fill="#fff", s=9.2):
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="#222" stroke-width=".9"/>'
    first = y + h / 2 - (len(lines) - 1) * 5.6 + 3.2
    return out + "".join(text(x + w / 2, first + i * 11.2, l, s if i == 0 else s - .8, "#111", "middle", 600 if i == 0 else 400) for i, l in enumerate(lines))


def fig_room():
    rng = np.random.default_rng(4)
    b = f'<rect x="76" y="6" width="190" height="96" fill="{PALE}" stroke="#222"/>'
    chain = [(98, 72), (134, 32), (172, 80), (210, 36), (246, 70)]
    for _ in range(95):
        x, y = rng.uniform(80, 257), rng.uniform(10, 91)
        if all(abs(x + 3 - a) > 13 or abs(y + 4 - c) > 15 for a, c in chain):
            b += f'<rect x="{x:.0f}" y="{y:.0f}" width="5" height="7" fill="#fff" stroke="{LIGHT}" stroke-width=".7" transform="rotate({rng.uniform(-30, 30):.0f} {x:.0f} {y:.0f})"/>'
    stops = [(58, 54)] + chain + [(284, 54)]
    for j, ((x1, y1), (x2, y2)) in enumerate(zip(stops, stops[1:])):
        d = np.hypot(x2 - x1, y2 - y1)
        s, e = (1 if j == 0 else 10) / d, (1 if j == 5 else 11) / d
        b += f'<line x1="{x1 + (x2 - x1) * s:.1f}" y1="{y1 + (y2 - y1) * s:.1f}" x2="{x2 - (x2 - x1) * e:.1f}" y2="{y2 - (y2 - y1) * e:.1f}" stroke="{DARK}" stroke-width="1.1" marker-end="url(#a)"/>'
    for n, (x, y) in enumerate(chain, 1):
        b += f'<rect x="{x - 6}" y="{y - 8}" width="12" height="16" fill="#fff" stroke="{DARK}" stroke-width="1.3"/>' + text(x, y + 3.2, n, 9, DARK, "middle", 700)
    return svg(340, 108, b + small(2, 38, 54, 32, ["Problem"]) + small(284, 38, 54, 32, ["Checker"]), "Search model")


def fig_pipe():
    b = ""
    for k, (lines, fill) in enumerate(((["Report"], "#fff"), (["Search", "top 10"], "#fff"), (["Read", "each alone"], PALE), (["Compare", "10 pairs"], PALE), (["Rank", "by score"], "#fff"))):
        x = 1 + k * 70
        b += small(x, 4, 57, 34, lines, fill) + (arrow(x + 58, 21, x + 69, 21) if k < 4 else "")
    return svg(340, 42, b, "Pipeline")


def fig_tube():
    b = f'<path d="M62 22H258L280 14M62 74H258L280 82" stroke="#222" fill="none"/><ellipse cx="280" cy="48" rx="8" ry="34" fill="{PALE}" stroke="#222"/>'
    b += small(1, 33, 48, 30, ["Report"]) + arrow(50, 48, 68, 48)
    for k, s in enumerate(("L1", "L2", "L3", "L4", "L5", "L6")):
        x = 73 + k * 31
        b += f'<path d="M{x} 31L{x + 10} 27V69L{x} 65Z" fill="{LIGHT}" stroke="{DARK}"/>' + text(x + 5, 91, s, 9, "#111", "middle") + arrow(x + 12, 48, x + 28, 48)
    return svg(340, 96, b + arrow(289, 48, 299, 48) + small(300, 33, 39, 30, ["Percept"], s=8.6), "Lens tube")


def axes(w, h, xt, yt, ymin, ymax, xlab, ylab, lines, legend):
    x0, y0, pw = 42, 8, 290
    fx, fy = (lambda v: x0 + v * pw), (lambda v: y0 + h - (v - ymin) / (ymax - ymin) * h)
    b = ""
    for t in yt:
        b += f'<line x1="{x0}" x2="{x0 + pw}" y1="{fy(t):.1f}" y2="{fy(t):.1f}" stroke="{GRID}" stroke-width=".6"/>' + text(x0 - 4, fy(t) + 3, f"{t * 100:.0f}", 9, "#111", "end")
    b += "".join(text(fx(v), y0 + h + 12, s, 9, "#111", "middle") for v, s in xt)
    b += text(x0 + pw / 2, y0 + h + 25, xlab, 9.4, "#111", "middle") + text(0, 0, ylab, 9.4, "#111", "middle", extra=f'transform="translate(11 {y0 + h / 2}) rotate(-90)"')
    for (xs, ys, color, dash) in lines:
        b += '<polyline points="' + " ".join(f"{fx(a):.1f},{fy(v):.1f}" for a, v in zip(xs, ys)) + f'" fill="none" stroke="{color}" stroke-width="1.6" stroke-dasharray="{dash}"/>'
    for k, name in enumerate(legend):
        x, y = 42 + (k % 2) * 150, y0 + h + 40 + (k // 2) * 12
        b += f'<line x1="{x}" x2="{x + 22}" y1="{y - 3}" y2="{y - 3}" stroke="{lines[k][2]}" stroke-width="1.6" stroke-dasharray="{lines[k][3]}"/>' + text(x + 27, y, name, 9, "#111")
    return svg(w, y0 + h + 42 + (len(legend) - 1) // 2 * 12, b, ylab)


def fig_sim():
    budgets = [v for v in room["budgets"] if v <= .5]
    lo, hi = np.log10(budgets[0]), np.log10(budgets[-1])
    xs = [(np.log10(v) - lo) / (hi - lo) for v in budgets]
    keys = (("function, both ends, two glances", "Function, 2 ends, 2 labels", DARK, ""), ("function, both ends", "Function, 2 ends", DARK, "6 2"),
            ("function", "Function, 1 end", DARK, "1.5 2"), ("topic", "Topic", MID, ""), ("random", "Random", "#a8572f", "4 2"))
    return axes(340, 104, [(x, f"{v * 100:g}") for x, v in zip(xs, budgets)], (0, .25, .5, .75, 1), 0, 1, "Pages read (% of room, log scale)", "Solved (%)",
                [(xs, room[k]["solved"][:len(xs)], c, d) for k, _, c, d in keys], [n for _, n, _, _ in keys])


def fig_errors():
    b, x0, w = "", 92, 244
    for k, (name, v) in enumerate((("Embedding search", search), ("Summary (local)", control), ("Full text (Claude)", F))):
        y, x = 4 + k * 24, x0
        b += text(x0 - 5, y + 12.5, name, 9, "#111", "end")
        for n, c, ink in ((int(v.sum()), DARK, "#fff"), (in_ten - int(v.sum()), LIGHT, "#111"), (N - in_ten, "#a8572f", "#fff")):
            b += f'<rect x="{x:.1f}" y="{y}" width="{n / N * w - 1:.1f}" height="18" fill="{c}"/>' + text(x + n / N * w / 2, y + 12.5, n, 9.4, ink, "middle", 600)
            x += n / N * w
    for x, c, s in ((92, DARK, "Correct"), (158, LIGHT, "Wrong pick"), (238, "#a8572f", "Not retrieved")):
        b += f'<rect x="{x}" y="80" width="9" height="9" fill="{c}"/>' + text(x + 13, 88, s, 9, "#111")
    return svg(340, 94, b, "Outcomes by method")


def fig_route():
    xs = [k / (len(curve) - 1) for k in range(len(curve))]
    return axes(340, 82, [(0, "0"), (.25, "25"), (.5, "50"), (.75, "75"), (1, "100")], (.55, .6, .65, .7), .54, .71, "Cases sent to the stronger model (%)", "Acc@1 (%)",
                [(xs, curve, DARK, ""), (xs, [curve[0] + (curve[-1] - curve[0]) * x for x in xs], "#a8572f", "4 2")], ["Smallest margin first", "Random order (expected)"])


i, n, o = (lambda s: f"<mi>{s}</mi>"), (lambda s: f"<mn>{s}</mn>"), (lambda s: f"<mo>{s}</mo>")
row = lambda *s: "<mrow>" + "".join(s) + "</mrow>"
sup, sub = (lambda a, b: f"<msup>{row(a)}{row(b)}</msup>"), (lambda a, b: f"<msub>{row(a)}{row(b)}</msub>")
m = lambda s: f"<math>{s}</math>"
word = lambda s: f"<mtext>{s}</mtext>"
count = iter(range(1, 20))
eq = lambda s: f'<div class="eq"><math display="block">{s}</math><span>({next(count)})</span></div>'
srd = row(i("s"), o("("), i("r"), o(","), i("d"), o(")"))
total = lambda s: "<msub><mo>∑</mo>" + row(i("d"), o("∈"), s) + "</msub>" + sup(i("e"), srd)
cand, good = sub(i("C"), i("r")), "<msubsup>" + i("C") + i("r") + o("+") + "</msubsup>"
fig = lambda k, body, cap: f'<figure>{body}<figcaption>Fig. {k}. {cap}</figcaption></figure>'
tab = lambda k, title, body, cls="": f'<table class="{cls}"><caption>TABLE {k}<br><span>{title}</span></caption>{body}</table>'
p1 = lambda v: f"{v.mean() * 100:.1f}"
line = lambda name, v: f"<tr><td>{name}</td><td>{p1(v)}</td><td>{p1(v[low])}</td><td>{p1(v[~low])}</td></tr>"
rec = lambda name, s: f"<tr><td>{name}</td>" + "".join(f"<td>{p1(top(s, k))}</td>" for k in (1, 10, 50)) + "</tr>"
sims = "".join(f"<tr><td>{name}</td><td>{room['plateau'][k] * 100:.0f}</td><td>{room[k]['solved'][room['budgets'].index(.02)] * 100:.0f}</td><td>{room[k]['median']:,.0f}</td></tr>"
               for k, name in (("topic", "Topic"), ("function", "Function, 1 end"), ("function, both ends", "Function, 2 ends"), ("function, both ends, two glances", "Function, 2 ends, 2 labels")))

BODY = f"""
<p class="abs"><b><i>Abstract</i>—Users often describe one software failure in very different words, which makes duplicate reports hard to find. We test whether comparing the structure of reports, through six fixed questions called lenses, finds duplicates better than comparing a plain summary. We then train the search step on past duplicates. The study uses 5,740 Visual Studio Code issues and only duplicate links stated by people. We exclude links in which only an automated bot named the match, which make up 60% of the links from a public dataset in the period studied. On {N} development cases, the lenses rank the correct report first in {p1(lenses)}% of cases and a one-sentence summary in {p1(control)}%, so no benefit from the lenses is shown. A stronger language model reading the full reports reaches {p1(F)}%, against {p1(search)}% for embedding search. Of its {N - int(F.sum())} errors, {N - in_ten} occur because search never retrieved the correct report. Training the embedding model on duplicates from 2018 to 2020 raises Recall@10 from {found.mean() * 100:.1f}% to {trained[10].mean() * 100:.1f}%, and two repeated training runs give the same value. All results are on development data; a separate set of causes remains unused for a final test.</b></p>
<p class="abs"><b><i>Index Terms</i>—duplicate bug reports, information retrieval, contrastive learning, large language models, label quality</b></p>

<h2>Introduction</h2>
<p class="first">After a software release, many users may report the same failure, but not in the same words. In one pair of Visual Studio Code (VS Code) reports, one user says that source control cannot find a git repository [1]. Another says that the terminal will not start because a system library version is missing [2]. The titles share no meaningful word, yet a comment links the reports as duplicates. Both follow the same release on the same older operating system.</p>
<p>A person can see past the wording to a shared structure: what changed, where it failed, and under what conditions. This paper asks whether a language model can be made to do the same by answering a fixed set of questions about each report.</p>
<p>The question comes from a broader view of intuition as search. Imagine a large room filled with pages, where a problem can be solved only by finding a few pages and using them in the right order. Trying every combination is impossible, so success depends on deciding what not to examine. Section III makes this idea precise. The rest of the paper tests one part of it: describing an item by its role rather than by its surface.</p>
<p>The contributions are:</p>
<ul><li>an analysis of who made the duplicate links in a public dataset, for one three-month period;</li><li>a controlled comparison of structured questions against a plain summary, with the main comparison and success rule fixed in advance;</li><li>an error analysis that separates failures of search from failures of judgment;</li><li>a trained retriever that reduces the failures of search, with a procedure that keeps test causes out of training; and</li><li>a simple model showing how label errors limit multi-step search.</li></ul>

<h2>Related Work</h2>
<p class="first">Cupid [3] combines a large language model with traditional retrieval for duplicate detection, so using a model to rewrite reports is not new. Zhang <i>et al.</i> [4] found that dataset age and the choice of issue tracker affect reported results, and that simple methods remain strong. Jahan and Rahman [5] showed that existing methods perform worse on duplicates whose text differs. Ravfogel <i>et al.</i> [6] found that common embeddings are poorly suited to matching texts by abstract description.</p>
<p>Clio [7] extracts facets from conversations with a model and then clusters them. In customer feedback analysis, recent work has measured how much themes change between runs [8] and whether generated taxonomies are useful [9]. Our question is narrower: does structure add anything beyond a plain rewrite, when judged against links made by people?</p>

<h2>A Model of Search by Role</h2>
<h3>Size of the Search</h3>
<p class="first">Let a library hold {m(i("M"))} items, and let a problem need {m(i("L"))} of them in the right order (Fig. 1). A room measuring 50 m on each side holds about {m(n(2) + o("×") + sup(n(10), n(10)))} A4 sheets. For {m(i("L") + o("=") + n(12))}, the number of ordered choices is</p>
{eq(sup(i("M"), i("L")) + o("≈") + sup(row(o("("), n(2), o("×"), sup(n(10), n(10)), o(")")), n(12)) + o("≈") + sup(n(10), n(123)) + o("."))}
<p class="first">If good judgment leaves {m(i("b"))} plausible items at each step, the count falls to {m(sup(i("b"), i("L")))}. With {m(i("b") + o("=") + n(5))}, this is about 244 million, which a computer can check. The general problem is still hard: finding a shortest sequence of given permutations that produces a target permutation is NP-hard [10].</p>
{fig(1, fig_room(), "Search model. A solution is an ordered chain of a few items hidden in a large library. An answer is easy to check but hard to find.")}
<h3>Effect of Label Errors</h3>
<p class="first">Suppose each item turns one state into another, and has one label for the state it needs and one for the state it produces. Each label is correct with probability {m(i("q"))}, independently. A search that follows labels forward from the problem succeeds only if all {m(i("L"))} needed items are labeled correctly:</p>
{eq(sub(i("P"), n(1)) + o("=") + sup(i("q"), i("L")) + o("."))}
<p class="first">Now search from both ends. Let {m(i("f"))} be the position of the first item with a wrong forward label. The backward search must then reach every item from {m(i("f"))} to {m(i("L"))}, which needs {m(i("L") + o("−") + i("f") + o("+") + n(1))} correct labels. Summing over {m(i("f"))} gives</p>
{eq(sub(i("P"), n(2)) + o("=") + sup(i("q"), i("L")) + o("+") + "<munderover><mo>∑</mo>" + row(i("f"), o("="), n(1)) + i("L") + "</munderover>" + sup(i("q"), row(i("f"), o("−"), n(1))) + o("(") + n(1) + o("−") + i("q") + o(")") + sup(i("q"), row(i("L"), o("−"), i("f"), o("+"), n(1))))}
{eq(o("=") + sup(i("q"), i("L")) + o("[") + n(1) + o("+") + i("L") + o("(") + n(1) + o("−") + i("q") + o(")") + o("]") + o("."))}
<h3>Simulation</h3>
<p class="first">We simulate 400 libraries of 20,000 items with {m(i("L") + o("=") + n(6))} and {m(i("q") + o("=") + n("0.9"))}. Reading an item costs one unit and looking at a label is free. For comparison, items are also grouped by topic, and a needed item is filed under a random topic with probability 0.3. When the labels lead nowhere, the search reads the remaining items at random.</p>
{tab("I", "Simulated Search", "<tr><th style='width:43%'>Strategy</th><th>Predicted (%)</th><th>Solved at 2% (%)</th><th>Median read</th></tr>" + sims, "num")}
{fig(2, fig_sim(), "Simulated libraries solved against the share of items read.")}
<p class="first">Table I and Fig. 2 agree with the analysis. Predicted values are for the point where the labels run out. Labels by function reach most solutions early, while topic labels lose items that are filed elsewhere. This result follows from the assumed value of {m(i("q"))}. It is an illustration and not evidence about real text, where such labels must first be obtained.</p>

<h2>Data and Label Sources</h2>
<p class="first">Duplicate bug reports offer a small, checkable version of this problem: one item is needed instead of several, and known duplicates act as the checker. We began with GitBugs [11]. Only 371 of its 8,645 VS Code duplicate links (4%) have both reports in the file, so it cannot serve as a search collection. We therefore collected all 5,740 VS Code issues opened from January to March 2021.</p>
<p>For each link within this period, we searched the issue comments for the source of the claim. Table II shows the result. VS Code was running an experimental bot that suggested duplicates from similar text, and in 382 of the 633 GitBugs links (60%) only that bot named the match. These links come from 131 reports. All 131 were later labeled as duplicates, but no comment by a person says of which report, and in 304 of the 382 links the bot had listed five candidates.</p>
{tab("II", "Source of Duplicate Links", "<tr><th>Who named the match</th><th>GitBugs links</th><th>All links found</th></tr><tr><td>A person</td><td>239</td><td>379</td></tr><tr><td>Only the bot</td><td>382</td><td>382</td></tr><tr><td>No clear statement</td><td>12</td><td>12</td></tr><tr><td>Total</td><td>633</td><td>773</td></tr>", "num")}
<p>A bot suggestion may be correct, but it is not independent evidence. We use only the 379 links stated by people. We do not claim that bot links favor similar wording, because many of them join automatic crash reports whose titles are nearly identical by design. The finding also covers only this period.</p>
<p>Linked reports are grouped by cause. Of the resulting groups, 62 are used for development and 130 are held out. Splitting by cause keeps reports of one incident on one side. The development set has {N} cases. In {int(low.sum())} of them, the titles share less than 20% of their words.</p>

<h2>Method</h2>
<h3>Task</h3>
<p class="first">Given a new report {m(i("r"))}, a system ranks the reports that were opened before it. It succeeds if the first result has the same cause. Fig. 3 shows the steps.</p>
{fig(3, fig_pipe(), "Pipeline. Each report is read before the model sees any other.")}
<h3>Retrieval</h3>
<p class="first">We compare BM25 keyword search [12], nearest neighbors under a pretrained text embedding model [13], and an equal-weight fusion of the two rankings. The best method supplies ten candidates, {m(cand)}. A re-ranker cannot recover a report that is missing from this set, so</p>
{eq(word("Acc@1") + o("≤") + word("Recall@10") + o("."))}
<h3>Lenses</h3>
<p class="first">After judging five pairs by hand, the author chose the six questions in Table III. Fig. 4 shows the idea: each lens gives a different view of one event, and together they form a structured description, or percept. A local model, Qwen2.5 7B [14], answers L1 to L5 for each report alone. L1 to L3 must be supported by a quotation, and an answer is dropped if its quotation is not found in the report. L6 is scored when two reports are compared.</p>
{tab("III", "The Six Lenses", "<tr><th>Lens</th><th>Question</th></tr><tr><td>L1</td><td>What actually happened?</td></tr><tr><td>L2</td><td>Under what conditions?</td></tr><tr><td>L3</td><td>Where does it not happen?</td></tr><tr><td>L4</td><td>What useful fact is missing?</td></tr><tr><td>L5</td><td>Which part would an expert suspect?</td></tr><tr><td>L6</td><td>Could one fix solve both reports?</td></tr>")}
{fig(4, fig_tube(), "Lens tube, after the author’s original sketch.")}
<h3>Control</h3>
<p class="first">The same model writes a one-sentence summary of each report and scores pairs of summaries. Without this control, a gain from rewriting could be mistaken for a gain from structure.</p>
<h3>Combining Evidence</h3>
<p class="first">Each candidate {m(i("d"))} receives a weighted sum of clues {m(sub(i("c"), i("j")))}, such as the similarity of two answers to L2:</p>
{eq(srd + o("=") + "<munder><mo>∑</mo>" + i("j") + "</munder>" + sub(i("w"), i("j")) + sub(i("c"), i("j")) + o("(") + i("r") + o(",") + i("d") + o(")") + o("."))}
<p class="first">Let {m(good)} be the true matches in {m(cand)}. The weights minimize</p>
{eq(o("−") + "<munder><mo>∑</mo>" + i("r") + "</munder>" + sub(i("a"), i("r")) + "<mi>log</mi><mfrac>" + row(total(good)) + row(total(cand)) + "</mfrac>" + o("+") + "<mfrac><mn>1</mn><mn>2</mn></mfrac><msup>" + row(o("‖"), i("w"), o("−"), sub(i("w"), n(0)), o("‖")) + n(2) + "</msup>" + o(","))}
<p class="first">where {m(sub(i("a"), i("r")))} is the inverse of the number of cases sharing the cause of {m(i("r"))}, and {m(sub(i("w"), n(0)))} trusts search alone. Every case is scored with weights learned without its own cause.</p>
<h3>Stronger Reader</h3>
<p class="first">To separate the method from the ability of the small model, Claude Opus 5.6 judged the {in_ten} cases in which the correct report was among the ten candidates. It worked in two settings: from the full reports, cut to 1,500 characters, and from the local model’s summaries. Candidates were shuffled, and issue numbers, links and answers were removed. The other {N - in_ten} cases count as errors.</p>
<h3>Trained Retriever</h3>
<p class="first">The embedding model is also trained on pairs of reports that share a cause. For a batch of {m(i("B") + o("=") + n(32))} pairs from different causes, with unit vectors {m(sub(i("q"), i("k")))} for the newer report and {m(sub(i("d"), i("k")))} for the older one, the contrastive loss [15] is</p>
{eq(o("−") + "<mfrac><mn>1</mn>" + i("B") + "</mfrac><munder><mo>∑</mo>" + i("k") + "</munder><mi>log</mi><mfrac>" + sup(i("e"), row(i("τ"), sub(i("q"), i("k")), o("·"), sub(i("d"), i("k")))) + row("<munder><mo>∑</mo>" + i("l") + "</munder>", sup(i("e"), row(i("τ"), sub(i("q"), i("k")), o("·"), sub(i("d"), i("l"))))) + "</mfrac>" + o(","))}
<p class="first">averaged with the same loss in the other direction, with {m(i("τ") + o("=") + n(20) + o("."))} Only the top four of the 12 layers are trained, and gradients are computed in slices to fit in memory [16]. The training set has 2,720 causes from January 2018 to September 2020. It uses only links that people had stated by the end of 2020. A cause is removed if any chain of links joins it to a 2021 report. Settings were chosen on 194 validation cases from October to December 2020, before the trained model was scored on any development case. The longer history was added as a candidate after the first validation score.</p>
<h3>Evaluation</h3>
<p class="first">The main measure is Acc@1, the share of cases with a correct report in first place. Confidence intervals come from 5,000 paired bootstrap samples of whole causes, because reports of one incident are not independent. For the learned-lens, stronger-reader and trained-retriever tests, the main comparison was written down before any result was seen. A method is called better only if the 95% interval lies above zero.</p>

<h2>Results</h2>
<h3>Retrieval</h3>
<p class="first">Embedding search is the strongest retriever (Table IV) and supplies the candidates. It finds a correct report in the top ten for {in_ten} of {N} cases, which limits every re-ranker to {found.mean() * 100:.1f}%.</p>
{tab("IV", "Retrieval Results (%)", "<tr><th>Method</th><th>Acc@1</th><th>Recall@10</th><th>Recall@50</th></tr>" + rec("BM25", "A keywords") + rec("Embeddings", "B meaning") + rec("Fusion", "C both"), "num")}
<h3>Lenses Against the Summary</h3>
<p class="first">Tables V and VI give the main results. The six lenses score below the plain summary, and the interval includes zero, so no benefit is shown. The summary improves clearly on search.</p>
{tab("V", "Acc@1 by Title Overlap (%)", "<tr><th>Method</th><th>All</th><th>&lt; 0.2</th><th>≥ 0.2</th></tr>" + line("Embedding search", search) + line("Lenses, local model", lenses) + line("Summary, local model", control) + line("Summaries, Claude", G) + line("Full text, Claude", F), "num")}
{tab("VI", "Paired Differences in Acc@1 (Points)", "<tr><th>Comparison</th><th>Diff.</th><th>95% interval</th></tr><tr><td>Lenses − summary</td>" + gap(lenses, control) + "</tr><tr><td>Summary − search</td>" + gap(control, search) + "</tr><tr><td>Claude full text − summary</td>" + gap(F, control) + "</tr><tr><td>Claude summaries − summary</td>" + gap(G, control) + "</tr>", "num")}
<p>One likely reason is missing information. An answer to L3 survived for only 35 of 628 reports. Five further questions, three from the author’s notes and two suggested by the model from its search errors, were tested separately, and none was selected in any round. For one of them, what makes the problem go away, only 44 reports contained a supporting quotation. Learned weights were also no better than equal weights.</p>
<h3>Stronger Reader</h3>
<p class="first">Claude reading the full text is clearly better than the local summary method. Its largest gain is on pairs with little shared wording, from {p1(control[low])}% to {p1(F[low])}%. The reports therefore contain useful information that the local system does not use. The gain from Claude on summaries alone is not clear.</p>
{fig(5, fig_errors(), f"Outcomes for {N} cases. The number not retrieved is the same for all three because they share one set of candidates.")}
<p>Fig. 5 separates the errors. For the stronger reader, {N - in_ten} of {N - int(F.sum())} errors come from retrieval and {in_ten - int(F.sum())} from a wrong choice. In 8 of those {in_ten - int(F.sum())}, the correct report was its second choice. A perfect follow-up question between its top two would therefore add at most {8 / N * 100:.1f} points.</p>
<h3>Selective Use of the Stronger Reader</h3>
<p class="first">Calling the stronger model only on hard cases would reduce cost. As an exploratory check, we sent it the cases with the smallest score margin between the local method’s first two candidates. Fig. 6 shows no advantage over a random order. Among the {in_ten} cases, local accuracy was 70% for the half with smaller margins and 71% for the other half. The margin is not a useful sign of error here.</p>
{fig(6, fig_route(), "Accuracy as more cases are sent to the stronger model.")}

<h3>Trained Retriever</h3>
<p class="first">Most remaining errors come from search, so we trained it. Table VII gives the result. Recall@10, the main measure for this test, rises by {(trained[10] - found).mean() * 100:.1f} points. Training brings {back[0]} of the {N - in_ten} missing reports into the top ten and loses {"none" if not back[1] else back[1]}. In one recovered case, a report of a “forced strikethrough” on a word matches an earlier report that a variable “is marked deprecated”; the match moves from 17th place to third.</p>
{tab("VII", "Effect of Training the Retriever", "<tr><th>Measure</th><th>Before (%)</th><th>After (%)</th><th>Diff.</th><th>95% interval</th></tr>" + "".join(f"<tr><td>{name}</td><td>{p1(a)}</td><td>{p1(b)}</td>{gap(b, a)}</tr>" for name, a, b in (("Recall@10", found, trained[10]), ("Recall@50", top("B meaning", 50), trained[50]), ("Acc@1", search, trained[1]), ("Acc@1 with summary", control, whole))), "num")}
<p>The validation cases, which were also used to choose the settings, show a similar gain: Recall@10 rises from 79.4% to 82.5% (+3.1 points, interval +0.5 to +6.2). They do not confirm the gain in Acc@1, which is only +0.5 points there. Two more runs with other random seeds gave the same Recall@10 on the development cases, with the same four reports recovered. Their Acc@1 was 53.1%, and their gains in validation Recall@10 were 3.1 and 1.5 points. One run trained on 2020 alone gave 81.4% on validation, which is within the range of these runs, so the longer history shows no clear benefit. Pairs with little shared wording remain hard, with Recall@10 of {trained[10][low].mean() * 100:.1f}% after training.</p>
<p>Training did not clearly improve the full pipeline. With the summary step applied to the new candidates, Acc@1 is {p1(whole)}%, against {p1(control)}% before. The trained retriever alone already reaches {p1(trained[1])}%. On an Apple M2 laptop it takes about 0.03 s per report, while the summary step adds about 20 s for a difference of {(whole - trained[1]).mean() * 100:+.1f} points (interval 0.0 to +6.6). Where time or cost matters, the retriever alone is the better choice.</p>

<h2>Discussion</h2>
<p class="first">Three points follow. First, a plain control matters. Compared with search alone, the lenses might have looked promising; the summary shows that their structure added no measurable value. Second, the first filter sets the limit. Once the reader is strong, most remaining errors come from search, and training search on past duplicates recovers some of them, at almost no cost per report. Third, a fixed list asks for facts that people often leave out. Questions chosen to separate the actual candidates may work better, but this was not tested.</p>
<p>The results do not settle the broader idea in Section III. The task needs one matching item and not an ordered chain, and the system learns only the weights of its clues.</p>
<h2>Threats to Validity</h2>
<ul><li><i>Development data:</i> the cases were used repeatedly, so the scores may be optimistic. The held-out causes have not been used.</li><li><i>Label errors:</i> links stated by people can be wrong. The author has so far reviewed {pairs_done} of 30 planned pairs.</li><li><i>Prior exposure:</i> the stronger model may have seen these public issues in training.</li><li><i>Shared context:</i> each run of the stronger model judged several cases, and some were related. In the 69 cases without this problem, it scored 88%, against 67% for the local summary method. This check was added after the problem was noticed.</li><li><i>Scope:</i> the study covers one product and three months, and two incidents supply 33 of the {N} cases. Times come from one busy laptop.</li></ul>

<h2>Conclusion</h2>
<p class="first">Six structured questions were not shown to improve duplicate retrieval over a one-sentence summary. A stronger reader did better, and most of its errors came from search. Training the embedding model on past duplicates reduced those errors. The next step is to run the held-out test once with fixed methods. Later work will test an evolving record for each cause, and problems whose known solutions come from a different field, which would test the original idea more directly.</p>

<h2 class="plain">References</h2>
<ol class="refs">
<li>Microsoft, “Visual Studio Code issue 116126,” GitHub, 2021. [Online]. Available: <a href="https://github.com/microsoft/vscode/issues/116126">github.com/microsoft/vscode/issues/116126</a></li>
<li>Microsoft, “Visual Studio Code issue 115784,” GitHub, 2021. [Online]. Available: <a href="https://github.com/microsoft/vscode/issues/115784">github.com/microsoft/vscode/issues/115784</a></li>
<li>T. Zhang, I. C. Irsan, F. Thung, and D. Lo, “CUPID: Leveraging ChatGPT for more accurate duplicate bug report detection,” 2023, <a href="https://arxiv.org/abs/2308.10022">arXiv:2308.10022</a>.</li>
<li>T. Zhang <i>et al.</i>, “Duplicate bug report detection: How far are we?” 2022, <a href="https://arxiv.org/abs/2212.00548">arXiv:2212.00548</a>.</li>
<li>S. Jahan and M. M. Rahman, “Towards understanding the impacts of textual dissimilarity on duplicate bug report detection,” 2022, <a href="https://arxiv.org/abs/2212.09976">arXiv:2212.09976</a>.</li>
<li>S. Ravfogel, V. Pyatkin, A. D. N. Cohen, A. Manevich, and Y. Goldberg, “Description-based text similarity,” 2023, <a href="https://arxiv.org/abs/2305.12517">arXiv:2305.12517</a>.</li>
<li>A. Tamkin <i>et al.</i>, “Clio: Privacy-preserving insights into real-world AI use,” 2024, <a href="https://arxiv.org/abs/2412.13678">arXiv:2412.13678</a>.</li>
<li>V. Bagal, R. Ganta, and P. Chellingi, “Same feedback, different answer: Measuring run-to-run instability in frontier-model customer feedback analysis,” 2026, <a href="https://arxiv.org/abs/2610.08036">arXiv:2610.08036</a>.</li>
<li>P. Chellingi, R. G, and V. Bagal, “From plausible hierarchies to useful taxonomies: Evaluating agentic harnesses on customer feedback,” 2026, <a href="https://arxiv.org/abs/2610.09377">arXiv:2610.09377</a>.</li>
<li>S. Even and O. Goldreich, “The minimum-length generator sequence problem is NP-hard,” <i>J. Algorithms</i>, vol. 2, no. 3, pp. 311–313, Sep. 1981, <a href="https://doi.org/10.1016/0196-6774(81)90029-8">doi: 10.1016/0196-6774(81)90029-8</a>.</li>
<li>A. Patil, S. Tao, and A. Jadon, “GitBugs: Bug reports for duplicate detection, retrieval augmented generation, triage, and more,” 2025, <a href="https://arxiv.org/abs/2504.09651">arXiv:2504.09651</a>.</li>
<li>S. Robertson and H. Zaragoza, “The probabilistic relevance framework: BM25 and beyond,” <i>Found. Trends Inf. Retr.</i>, 2009, <a href="https://doi.org/10.1561/1500000019">doi: 10.1561/1500000019</a>.</li>
<li>Z. Nussbaum, J. X. Morris, B. Duderstadt, and A. Mulyar, “Nomic Embed: Training a reproducible long context text embedder,” 2024, <a href="https://arxiv.org/abs/2402.01613">arXiv:2402.01613</a>.</li>
<li>Qwen Team, “Qwen2.5 technical report,” 2024, <a href="https://arxiv.org/abs/2412.15115">arXiv:2412.15115</a>.</li>
<li>A. van den Oord, Y. Li, and O. Vinyals, “Representation learning with contrastive predictive coding,” 2018, <a href="https://arxiv.org/abs/1807.03748">arXiv:1807.03748</a>.</li>
<li>L. Gao, Y. Zhang, J. Han, and J. Callan, “Scaling deep contrastive learning batch size under memory limited setup,” 2021, <a href="https://arxiv.org/abs/2101.06983">arXiv:2101.06983</a>.</li></ol>
"""
CSS = """
ol li { break-inside: avoid; }
@page { size: 8.5in 11in; margin: .72in .63in .82in; }
body { margin: 0; font: 10pt/11.7pt "Times New Roman", Times, serif; color: #000; }
h1 { font-size: 22pt; line-height: 26pt; font-weight: 400; text-align: center; margin: 0 0 10pt; text-wrap: balance; }
.author { text-align: center; font-size: 11pt; margin: 0 0 14pt; }
main { columns: 2; column-gap: .22in; text-align: justify; hyphens: auto; counter-reset: sec; }
p { margin: 0; text-indent: .14in; orphans: 2; widows: 2; } .first { text-indent: 0; } h3 + .first, h2 + .first { text-indent: .14in; }
.abs { font-size: 9pt; line-height: 10.6pt; margin-bottom: 5pt; }
h2 { font-size: 10pt; font-weight: 400; font-variant: small-caps; text-align: center; margin: 10pt 0 4pt; break-after: avoid; counter-increment: sec; counter-reset: sub; hyphens: none; }
h2::before { content: counter(sec, upper-roman) ". "; } h2.plain { counter-increment: none; } h2.plain::before { content: ""; }
h3 { font-size: 10pt; font-weight: 400; font-style: italic; text-align: left; margin: 6pt 0 2pt; break-after: avoid; counter-increment: sub; }
h3::before { content: counter(sub, upper-alpha) ". "; }
ul { margin: 3pt 0 4pt; padding-left: .19in; } li { margin: 0 0 1.5pt; }
.eq { display: flex; align-items: center; margin: 5pt 0; break-inside: avoid; } .eq math { flex: 1; font-size: 10pt; } .eq span { flex: none; }
figure { margin: 8pt 0 9pt; break-inside: avoid; } svg { width: 100%; display: block; font-family: Helvetica, Arial, sans-serif; }
figcaption { font-size: 8pt; line-height: 9.4pt; margin-top: 4pt; }
table { width: 100%; border-collapse: collapse; font-size: 8pt; line-height: 9.6pt; margin: 8pt 0 9pt; break-inside: avoid; border-top: .8pt solid; border-bottom: .8pt solid; text-align: left; hyphens: none; }
caption { font-size: 8pt; line-height: 9.8pt; text-align: center; margin-bottom: 4pt; } caption span { font-variant: small-caps; }
th { font-weight: 700; border-bottom: .5pt solid; padding: 2pt 4pt; vertical-align: bottom; } td { padding: 1.6pt 4pt; } .num :is(th, td):not(:first-child) { text-align: center; }
.refs { font-size: 8pt; line-height: 9.4pt; list-style: none; counter-reset: ref; margin: 0; padding: 0; text-align: left; hyphens: none; } .refs li { counter-increment: ref; padding-left: .24in; text-indent: -.24in; margin-bottom: 1.5pt; overflow-wrap: anywhere; }
.refs li::before { content: "[" counter(ref) "]"; display: inline-block; width: .24in; text-indent: 0; } a { color: inherit; text-decoration: none; }
"""

if __name__ == "__main__":
    page = HERE / "ieee.html"
    body = re.sub(r"<mo>([()\[\]])</mo>", r'<mo stretchy="false">\1</mo>', BODY)
    page.write_text(f'<!DOCTYPE html><html lang="en-US"><head><meta charset="utf-8"><title>{TITLE}</title><meta name="author" content="{AUTHOR}"><style>{CSS}</style></head>'
                    f'<body><h1>{TITLE}</h1><p class="author">{AUTHOR}</p><main>{body}</main></body></html>')
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={HERE / 'samecause-ieee.pdf'}", page.as_uri()],
                   check=True, capture_output=True, timeout=60)
    print("built")
