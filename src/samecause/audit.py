"""A person judges pairs without seeing the labels. The key stays on disk and is never read here."""
import json
from datetime import datetime, timezone
from pathlib import Path

from .data import Report

VERDICTS = ("same", "different", "unsure")


def answers(folder: Path) -> dict:
    file = folder / "audit_answers.json"
    return json.loads(file.read_text()) if file.exists() else {}


def pairs(folder: Path, reports: dict[int, Report]) -> dict:
    def show(n: int) -> dict:
        return {"title": reports[n].title, "body": reports[n].body[:3000], "date": reports[n].created[:10]}
    listed = json.loads((folder / "audit_pairs.json").read_text())
    return {"pairs": [{"id": p["id"], "a": p["a"], "b": p["b"], "words": p["words"],
                       "originals": [show(p["new"]), show(p["old"])]} for p in listed], "answers": answers(folder)}


def save(folder: Path, request: dict) -> dict:
    known = {str(p["id"]) for p in json.loads((folder / "audit_pairs.json").read_text())}
    number, verdict, reason = str(request["id"]), request["verdict"], str(request["reason"]).strip()
    if number not in known or verdict not in VERDICTS:
        raise ValueError("That pair or answer is not on the list.")
    if not 5 <= len(reason) <= 1000:
        raise ValueError("Write a short reason first.")
    done = answers(folder)
    # keep the first answer too, so a changed mind stays visible
    first = done.get(number, {}).get("first", verdict)
    done[number] = {"verdict": verdict, "reason": reason, "first": first, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    part = folder / "audit_answers.part"
    part.write_text(json.dumps(done, indent=1, ensure_ascii=False))
    part.replace(folder / "audit_answers.json")
    return {"saved": len(done)}
