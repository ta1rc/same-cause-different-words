"""Check the fetched window is complete, then grade the evidence behind every duplicate link.

Usage: link_evidence.py <issues_dir> <gitbugs_dir> <out_csv>
Evidence, strongest first:
  staff    a comment by someone with a project role says one issue duplicates the other
  user     the same, from anyone else
  bot      the only mention is VS Code's "Experimental duplicate detection" bot, which guesses by text similarity
  none     only the GitBugs file claims it
GitHub's own "marked as duplicate" events are also read; this window has none.
"""
import collections, csv, json, re, sys
from pathlib import Path

HOME = "microsoft/vscode"
START, END = "2021-01-01", "2021-04-01"
src, gb, out = map(Path, sys.argv[1:4])
issues, absent = {}, set()
for f in src.glob("*.json"):
    o = json.loads(f.read_text()); absent |= set(o["absent"])
    issues |= {i["number"]: i for i in o["issues"]}
seen = set(issues) | absent
print("numbers", min(seen), "-", max(seen), "| missing batches:", max(seen) - min(seen) + 1 - len(seen))
print("issues", len(issues), "not issues", len(absent))
pool = {n: i for n, i in issues.items() if START <= i["createdAt"][:10] < END}
print("first/last date fetched", min(i["createdAt"] for i in issues.values()), max(i["createdAt"] for i in issues.values()))
print("POOL", len(pool), "| by month", sorted(collections.Counter(i["createdAt"][:7] for i in pool.values()).items()))
print("empty bodies", sum(not (i["body"] or "").strip() for i in pool.values()),
      "| body edited later", sum(bool(i["lastEditedAt"]) for i in pool.values()),
      "| comments cut off", sum(i["comments"]["totalCount"] > len(i["comments"]["nodes"]) for i in pool.values()))
dup = {n for n, i in pool.items() if any(l["name"] == "*duplicate" for l in i["labels"]["nodes"])}
print("labelled *duplicate", len(dup))

REF = re.compile(r"\b(?:duplicates?|dup|dupe)\b(?:[^\n#]{0,25}?|\s{1,4})(?:https?://(?:www\.)?github\.com/([\w.-]+/[\w.-]+)/issues/(\d+)|([\w.-]+/[\w.-]+)?#(\d+))", re.I)
ANY = re.compile(r"(?:github\.com/microsoft/vscode/issues/|(?<![\w/])#)(\d+)", re.I)
STAFF = {"OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR"}
ev = collections.defaultdict(set); other_repo = 0; older = set()
for n, i in pool.items():
    refs = []
    for t in i["timelineItems"]["nodes"]:
        c = (t or {}).get("canonical") or {}
        if c: refs.append(("staff", c["repository"]["nameWithOwner"].lower(), c["number"]))
    for c in i["comments"]["nodes"]:
        if "Experimental duplicate detection" in c["body"]:
            refs += [("bot", HOME, int(x)) for x in ANY.findall(c["body"])]
            continue
        who = "staff" if c["authorAssociation"] in STAFF else "user"
        text = "\n".join(l for l in c["body"].splitlines() if not l.startswith(">"))
        for m in REF.finditer(text):
            refs.append((who, (m[1] or m[3] or HOME).lower(), int(m[2] or m[4])))
        # "Closing in favour of #123 /duplicate": the command and the number are apart
        nums = set(ANY.findall(text))
        if re.search(r"(?m)(^|\s)/duplicate\b", text) and len(nums) == 1: refs.append((who, HOME, int(*nums)))
    for kind, repo, m in refs:
        if kind == "bot" and m != n and m in pool: ev[min(n, m), max(n, m)].add("bot")
        elif kind == "bot": continue
        elif repo != HOME: other_repo += 1
        elif m != n and m in pool: ev[min(n, m), max(n, m)].add(kind)
        elif m != n and m < min(pool): older.add(n)
gitbugs = set()
for r in list(csv.reader((gb / "vscode_bugs-combined.csv").open()))[1:]:
    a = int(re.search(r"\d+", r[0])[0])
    gitbugs |= {(min(a, d), max(a, d)) for d in map(int, re.findall(r"\d+", r[1])) if a != d}
for p in gitbugs:
    if p[0] in pool and p[1] in pool: ev[p].add("gitbugs")
bot_only = [p for p, s in ev.items() if s == {"bot"}]
for p in bot_only: del ev[p]  # nobody, not even GitBugs, calls these duplicates
print("bot suggestions nobody else adopted", len(bot_only))
grade = lambda s: next((g for g in ("staff", "user", "bot") if g in s), "none")
gbp = [s for s in ev.values() if "gitbugs" in s]
print("GITBUGS links in pool", len(gbp), collections.Counter(map(grade, gbp)))
print("human-backed links the bot had also suggested", sum(grade(s) in ("staff", "user") and "bot" in s for s in ev.values()))
print("links to another repository", other_repo, "| reports whose match is older than the window", len(older))
print("LINKS in pool", len(ev), collections.Counter(grade(s) for s in ev.values()), "| human-backed but absent from GitBugs", sum("gitbugs" not in s for s in ev.values()))

STOP = set("the a an is in to of on and for when not with it i after be does from as by at this that vs code vscode".split())
tok = lambda t: {w for w in re.findall(r"[a-z]+", t.lower()) if w not in STOP and len(w) > 1}
rows = []
for (a, b), s in sorted(ev.items()):
    A, B = tok(pool[a]["title"]), tok(pool[b]["title"])
    rows.append([a, b, grade(s), int("bot" in s), int("gitbugs" in s), round(len(A & B) / max(1, len(A | B)), 3)])
bands = collections.defaultdict(collections.Counter)
for _, _, g, _, _, j in rows: bands["zero" if j == 0 else "under .2" if j < .2 else ".2 and up"][g] += 1
for k, v in bands.items(): print("  title overlap", k, sum(v.values()), dict(v))
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", newline="") as f:
    csv.writer(f).writerows([["older", "newer", "evidence", "bot_suggested", "in_gitbugs", "title_overlap"], *rows])

def median(x): x = sorted(x); return x[len(x) // 2]
human = [r for r in rows if r[2] in ("staff", "user")]
print("median title overlap: human-backed", median([r[5] for r in human]), "| bot only", median([r[5] for r in rows if r[2] == "bot"]))
members = {n for r in human for n in r[:2]}
print("reports in at least one human-backed link", len(members), "| links older than window excluded:", len(older - members), "reports")
