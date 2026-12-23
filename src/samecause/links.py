"""Read who said two reports are duplicates. A bot's suggestion is kept apart from a person's statement."""
import re
from typing import NamedTuple

HOME = "microsoft/vscode"
STAFF = {"OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR"}
BOT_MARK = "Experimental duplicate detection"
REF = re.compile(r"\b(?:duplicates?|dup|dupe)\b(?:[^\n#]{0,25}?|\s{1,4})(?:https?://(?:www\.)?github\.com/([\w.-]+/[\w.-]+)"
                 r"/issues/(\d+)|([\w.-]+/[\w.-]+)?#(\d+))", re.I)
ANY = re.compile(r"(?:github\.com/microsoft/vscode/issues/|(?<![\w/])#)(\d+)", re.I)


class Statement(NamedTuple):
    who: str  # "staff", "user" or "bot"
    repo: str
    number: int
    when: str  # ISO time, so later knowledge can be left out of training


def statements(issue: dict) -> list[Statement]:
    """Every "this duplicates X" found on one issue."""
    found = []
    for event in issue["timelineItems"]["nodes"]:
        target = (event or {}).get("canonical") or {}
        if target:
            found.append(Statement("staff", target["repository"]["nameWithOwner"].lower(), target["number"], event["createdAt"]))
    for comment in issue["comments"]["nodes"]:
        body, when = comment["body"], comment["createdAt"]
        if BOT_MARK in body:
            found += [Statement("bot", HOME, int(n), when) for n in ANY.findall(body)]
            continue
        who = "staff" if comment["authorAssociation"] in STAFF else "user"
        text = "\n".join(line for line in body.splitlines() if not line.startswith(">"))
        for m in REF.finditer(text):
            found.append(Statement(who, (m[1] or m[3] or HOME).lower(), int(m[2] or m[4]), when))
        # "Closing in favour of #123 /duplicate": the command and the number are apart
        numbers = set(ANY.findall(text))
        if re.search(r"(?m)(^|\s)/duplicate\b", text) and len(numbers) == 1:
            found.append(Statement(who, HOME, int(*numbers), when))
    return found
