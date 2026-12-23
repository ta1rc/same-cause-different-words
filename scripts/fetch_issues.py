"""Fetch every VS Code issue in a number range from GitHub, resumably.

Usage: fetch_issues.py <first> <last> <out_dir>
Writes one JSON file per batch. A rerun skips finished batches. Pull requests come back as null and are
recorded under "absent", so a gap is never silent. User names are not stored.
"""
import json, subprocess, sys, time
from pathlib import Path

BATCH = 40
FIELDS = """number title body createdAt closedAt lastEditedAt state stateReason authorAssociation
labels(first:20){nodes{name}}
comments(first:40){totalCount nodes{createdAt authorAssociation author{__typename} body}}
timelineItems(first:10,itemTypes:[MARKED_AS_DUPLICATE_EVENT]){nodes{... on MarkedAsDuplicateEvent{createdAt
  canonical{... on Issue{number repository{nameWithOwner}}}}}}"""

def query(numbers):
    body = " ".join(f"i{n}:issue(number:{n}){{{FIELDS}}}" for n in numbers)
    q = f'query{{rateLimit{{cost remaining}} repository(owner:"microsoft",name:"vscode"){{{body}}}}}'
    for attempt in range(5):
        p = subprocess.run(["gh", "api", "graphql", "-f", "query=" + q], capture_output=True, text=True)
        try:
            o = json.loads(p.stdout)
            repo = o["data"]["repository"]
            # Only "not an issue" may be null. Anything else is a real failure and must be retried.
            bad = [e for e in o.get("errors", []) if e.get("type") != "NOT_FOUND"]
            if repo and not bad and len(repo) == len(numbers):
                return repo, o["data"]["rateLimit"]
            why = bad[:1]
        except (json.JSONDecodeError, KeyError, TypeError):
            why = p.stderr[:200]
        print("retry", numbers[0], attempt, why, flush=True)
        time.sleep(5 * 2 ** attempt)
    raise SystemExit(f"batch starting {numbers[0]} failed; rerun to resume")

def main():
    first, last, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    for lo in range(first, last + 1, BATCH):
        nums = list(range(lo, min(lo + BATCH, last + 1)))
        f = out / f"{nums[0]}-{nums[-1]}.json"
        if f.exists():
            continue
        repo, rate = query(nums)
        rec = {"issues": [v for v in repo.values() if v], "absent": [n for n in nums if repo[f"i{n}"] is None]}
        tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(rec)); tmp.rename(f)
        if (lo - first) // BATCH % 20 == 0:
            print(lo, "remaining quota", rate["remaining"], "cost", rate["cost"], flush=True)
        time.sleep(0.3)
    print("done", flush=True)

main()
