"""Which side of each duplicate link is missing, and which issue window would fix it? Usage: coverage.py <raw_dir>"""
import collections, csv, io, json, random, re, subprocess, sys, zipfile
from pathlib import Path
csv.field_size_limit(10**9); raw = Path(sys.argv[1])
with zipfile.ZipFile(raw / "vscode_bugs.csv.zip") as z:
    rows = list(csv.DictReader(io.TextIOWrapper(z.open("vscode_bugs.csv"), encoding="utf-8", errors="replace")))
date = {int(r["Issue id"]): r["Created"][:10] for r in rows}
links = set()
for r in list(csv.reader((raw / "vscode_bugs-combined.csv").open()))[1:]:
    a = int(re.search(r"\d+", r[0])[0])
    for d in map(int, re.findall(r"\d+", r[1])):  # some ids carry stray punctuation, e.g. '119370.'
        if a != d: links.add((min(a, d), max(a, d)))
print("undirected links", len(links), "both present", sum(a in date and b in date for a, b in links))
print("older/newer present:", collections.Counter((a in date, b in date) for a, b in links))
print("id range", min(date), max(date), "| linked ids beyond max:", sum(b > max(date) for _, b in links))
ids = sorted(date)
def num(day):  # first issue number on/after a day, robust to order noise
    return min(i for i in ids if date[i] >= day and i > 1000)
print("window, issue-number span, reports in file, links inside window")
for s, e in [("2020-10-01","2021-01-01"),("2021-01-01","2021-04-01"),("2021-01-01","2021-07-01"),("2021-02-01","2021-04-01"),("2022-06-01","2022-09-01"),("2022-10-01","2023-01-01"),("2023-01-01","2023-04-01"),("2023-01-01","2023-07-01")]:
    lo, hi = num(s), num(e); inside = [l for l in links if lo <= l[0] and l[1] < hi]
    print(" ", s, e, hi-lo, sum(lo <= i < hi for i in ids), len(inside))
random.seed(3)
miss = sorted({i for l in links for i in l if i not in date and i <= max(date)})
s = random.sample(miss, 60)
q = 'query{repository(owner:"microsoft",name:"vscode"){' + " ".join(f'i{i}:issue(number:{i}){{state stateReason labels(first:12){{nodes{{name}}}}}}' for i in s) + "}}"
o = json.loads(subprocess.run(["gh","api","graphql","-f","query="+q],capture_output=True,text=True).stdout)["data"]["repository"]
v = [x for x in o.values() if x]
print("missing linked issues sampled", len(s), "exist", len(v), collections.Counter((x["state"], x["stateReason"]) for x in v))
print(collections.Counter(n["name"] for x in v for n in x["labels"]["nodes"]).most_common(8))
s = random.sample(ids, 60)
q = 'query{repository(owner:"microsoft",name:"vscode"){' + " ".join(f'i{i}:issue(number:{i}){{labels(first:12){{nodes{{name}}}}}}' for i in s) + "}}"
o = json.loads(subprocess.run(["gh","api","graphql","-f","query="+q],capture_output=True,text=True).stdout)["data"]["repository"]
print("in-file sample labels", collections.Counter(n["name"] for x in o.values() if x for n in x["labels"]["nodes"]).most_common(5))
