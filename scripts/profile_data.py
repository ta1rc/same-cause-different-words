"""Profile the GitBugs VS Code files without extracting them. Usage: profile_data.py <raw_dir>"""
import collections, csv, io, re, statistics as st, sys, zipfile
from pathlib import Path

csv.field_size_limit(10**9)
raw = Path(sys.argv[1])
with zipfile.ZipFile(raw / "vscode_bugs.csv.zip") as z:
    name = next(n for n in z.namelist() if n.endswith(".csv") and not n.startswith("__MACOSX"))
    rows = list(csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8", errors="replace")))
print("columns:", list(rows[0]), "\nrows:", len(rows))
idc = next(c for c in rows[0] if "id" in c.lower().split())
by = {r[idc].strip().lstrip("#"): r for r in rows}
print("unique ids:", len(by))
for c in rows[0]:
    print(f"  empty {c}: {sum(not (r[c] or '').strip() for r in rows)}")
for c in ("Status", "Priority", "Resolution"):
    if c in rows[0]: print(c, collections.Counter(r[c] for r in rows).most_common(6))
print("sample dates:", [r["Created"] for r in rows[:3]])
print("by year:", sorted(collections.Counter(r["Created"][:4] for r in rows).items()))
L = [len(r["Description"] or "") for r in rows]
print("description chars: median", st.median(L), "p90", sorted(L)[int(.9 * len(L))], "max", max(L))

links = set(); groups = 0
for r in list(csv.reader((raw / "vscode_bugs-combined.csv").open()))[1:]:
    groups += 1
    for d in re.findall(r"\d+", r[1]): links.add((r[0].strip(), d))
und = {frozenset(l) for l in links if l[0] != l[1]}
both = [tuple(l) for l in und if all(i in by for i in l)]
print("mapping rows", groups, "directed links", len(links), "self", sum(a == b for a, b in links),
      "undirected", len(und), "both reports present", len(both))
par = {}
def find(x):
    par.setdefault(x, x)
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for a, b in both: par[find(a)] = find(b)
size = collections.Counter(collections.Counter(find(x) for x in list(par)).values())
print("cause groups:", sum(size.values()), "sizes:", sorted(size.items()))
mon = collections.Counter(r["Created"][:7] for r in rows)
later = collections.Counter(max(by[a]["Created"], by[b]["Created"])[:7] for a, b in both)
print("busiest months (reports, links whose later report falls there):")
for m, n in later.most_common(12): print("  ", m, mon[m], n)
