"""Local web app. Nothing leaves this computer. Usage: uv run python -m samecause.server [port]"""
import json
import sys
import threading
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import audit
from .bm25 import BM25, tokenize
from .cases import time_order
from .data import Report, load_reports
from .embed import embed, embed_cached, nearest
from .evaluate import mean, recall_at_k
from .judge import ask, judge, scores

ROOT = Path(__file__).parents[2]
CACHE = ROOT / "data/cache/judge"
WORDS, MEANING = "A keywords", "B meaning"
JS, CSS, HTML = "text/javascript", "text/css", "text/html"
PAGES = {"/": ("index.html", HTML), "/story.js": ("story.js", JS), "/story.css": ("story.css", CSS),
         "/map.json": ("map.json", "application/json"), "/sketch.jpg": ("sketch.jpg", "image/jpeg"), "/compare": ("compare.html", HTML),
         "/compare.js": ("compare.js", JS), "/judge": ("judge.html", HTML), "/compare.css": ("compare.css", CSS)}
PAGES |= {f"/vendor/{n}": (f"vendor/{n}", JS) for n in ("three.module.min.js", "three.core.min.js", "RoomEnvironment.js",
                                                        "gsap.min.js", "ScrollTrigger.min.js",
                                                        *(f"postprocessing/{m}.js" for m in ("EffectComposer", "RenderPass", "UnrealBloomPass", "OutputPass", "ShaderPass", "MaskPass", "Pass")),
                                                        *(f"shaders/{m}.js" for m in ("CopyShader", "LuminosityHighPassShader", "OutputShader")))}


class App:
    def __init__(self):
        self.reports = load_reports(ROOT / "data/raw/vscode_2021q1")
        self.cases = {c["query"]: c for c in json.loads((ROOT / "data/interim/baseline_dev.json").read_text())}
        self.order = time_order(self.reports)
        text = [f"search_document: {self.reports[n].title}\n{self.reports[n].body}" for n in self.order]
        self.vectors = embed_cached(text, ROOT / "data/cache/embeddings")
        self.index = BM25()
        for n in self.order:
            self.index.add(n, tokenize(f"{self.reports[n].title} {self.reports[n].body}"))
        self.one_at_a_time = threading.Lock()  # the laptop runs one model call at a time

    def show(self, r: Report) -> dict:
        return {"number": r.number, "title": r.title, "body": r.body[:1500], "date": r.created[:10]}

    def new_report(self, request: dict) -> Report:
        if "query" in request:
            if request["query"] not in self.cases:
                raise ValueError("That report is not one of the practice cases.")
            return self.reports[request["query"]]
        text = str(request.get("text", "")).strip()
        if not 10 <= len(text) <= 4000:
            raise ValueError("Write between 10 and 4,000 characters.")
        title, _, body = text.partition("\n")
        return Report(-zlib.crc32(text.encode()) - 1, title, body.strip(), "")

    def ranks(self, new: Report) -> tuple[list[int], list[int]]:
        if new.number in self.cases:  # stored results saw only earlier reports
            case = self.cases[new.number]
            return case[WORDS][:10], case[MEANING][:10]
        full = f"{new.title}\n{new.body}"
        words = [n for n, _ in self.index.search(tokenize(full), 10)]
        return words, [self.order[i] for i in nearest(embed(["search_query: " + full[:6000]])[0], self.vectors, 10)]

    def judged(self, new: Report, meaning: list[int], asker) -> dict | None:
        found = judge("lenses", new, [self.reports[n] for n in meaning], CACHE, asker)
        if not found:
            return None
        order, raw = found
        return {"order": order, "happened": raw["happened"], "conditions": raw["conditions"],
                "scores": scores(new.number, meaning, raw)}

    def search(self, request: dict) -> dict:
        new = self.new_report(request)
        words, meaning = self.ranks(new)
        older = self.order.index(new.number) if new.number in self.cases else len(self.order)
        return {"report": self.show(new), "older": older, "words": words, "meaning": meaning,
                "answers": self.cases[new.number]["answers"] if new.number in self.cases else None,
                "candidates": {n: self.show(self.reports[n]) for n in {*words, *meaning}},
                "judged": self.judged(new, meaning, None)}

    def lenses(self, request: dict) -> dict:
        new = self.new_report(request)
        with self.one_at_a_time:
            return self.judged(new, self.ranks(new)[1], ask)

    def overview(self) -> dict:
        cases = list(self.cases.values())
        groups = [("All complaints", cases), ("Titles quite alike", [c for c in cases if c["overlap"] >= .2]),
                  ("Titles a little alike", [c for c in cases if 0 < c["overlap"] < .2]),
                  ("Titles share no words", [c for c in cases if c["overlap"] == 0])]
        table = [{"label": label, "count": len(g), **{key: mean([recall_at_k(c[system], frozenset(c["answers"]), 10) for c in g])
                  for key, system in (("words", WORDS), ("meaning", MEANING))}} for label, g in groups]
        file = ROOT / "data/interim/judge_dev.json"
        rows = json.loads(file.read_text()) if file.exists() else []
        first = {k: mean([r[k] for r in rows]) for k in "BDE"} if rows else None
        return {"reports": len(self.reports), "table": table, "first": first,
                "cases": [{"number": c["query"], "title": self.reports[c["query"]].title} for c in cases]}


def handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        def send(self, status: int, body: bytes, kind: str):
            self.send_response(status)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def reply(self, action):
            try:
                status, out = 200, action()
            except (ValueError, KeyError, TypeError) as error:
                status, out = 400, {"error": str(error)}
            except OSError:
                status, out = 503, {"error": "The AI model is not answering. Open Ollama, then try again."}
            self.send(status, json.dumps(out).encode(), "application/json")

        def do_GET(self):
            if self.path == "/api/overview":
                self.reply(app.overview)
            elif self.path == "/api/pairs":
                self.reply(lambda: audit.pairs(ROOT / "data/interim", app.reports))
            elif self.path in PAGES:
                name, kind = PAGES[self.path]
                self.send(200, (ROOT / "web" / name).read_bytes(), kind)
            else:
                self.send(404, b"Not found", "text/plain")

        def do_POST(self):
            action = {"/api/search": app.search, "/api/lenses": app.lenses,
                      "/api/judge": lambda request: audit.save(ROOT / "data/interim", request)}.get(self.path)
            size = int(self.headers.get("Content-Length") or 0)
            if not action or size > 20_000 or "application/json" not in self.headers.get("Content-Type", ""):
                return self.send(404, b"Not found", "text/plain")
            data = self.rfile.read(size)
            self.reply(lambda: action(json.loads(data)))

        def log_message(self, *args):
            pass

    return Handler


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8123
    server = ThreadingHTTPServer(("127.0.0.1", port), handler(App()))
    print(f"Samecause is ready at http://localhost:{port}", flush=True)
    server.serve_forever()
