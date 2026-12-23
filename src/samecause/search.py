"""Search past reports by meaning, with the trained model when it is there.

Usage: uv run --group train samecause "The terminal will not open after the update"
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from .cases import time_order
from .data import Report, load_reports
from .embed import nearest

ROOT = Path(__file__).parents[2]
WEIGHTS = ROOT / "data/models/search.pt"


def saved_vectors(encoder, texts: list[str], side: str, name: str, folder: Path) -> np.ndarray:
    """Read each text once. The file name covers the model and every text, so changed text is never served stale."""
    key = hashlib.sha256(json.dumps([name, side, texts]).encode()).hexdigest()[:24]
    file = folder / f"search_{key}.npy"
    if not file.exists():
        folder.mkdir(parents=True, exist_ok=True)
        part = folder / f"search_{key}.part.npy"
        np.save(part, encoder.read(texts, side))
        part.rename(file)
    return np.load(file)


class Search:
    """weights=None uses the model as published by its authors."""

    def __init__(self, reports: dict[int, Report], weights: Path | None = WEIGHTS, encoder=None, cache: Path = ROOT / "data/cache"):
        if encoder is None:
            from .tune import READ, Encoder
            encoder = Encoder()
            if weights:
                encoder.load(weights)
            self.name = f"{hashlib.sha256(weights.read_bytes()).hexdigest()[:16] if weights else 'untouched'}-{READ}"
        else:
            self.name = "custom"
        self.reports, self.encoder, self.cache = reports, encoder, cache
        self.order = time_order(reports)
        self.place = {n: i for i, n in enumerate(self.order)}
        self.vectors = saved_vectors(encoder, [self.text(reports[n]) for n in self.order], "document", self.name, cache)

    @staticmethod
    def text(r: Report) -> str:
        return f"{r.title}\n{r.body}"

    def before(self, numbers: list[int], k: int = 50) -> dict[int, list[int]]:
        """For reports already in the pool: search only what was opened earlier."""
        asked = saved_vectors(self.encoder, [self.text(self.reports[n]) for n in numbers], "query", self.name, self.cache)
        return {n: [self.order[i] for i in nearest(v, self.vectors[:self.place[n]], k)] for n, v in zip(numbers, asked, strict=True)}

    def find(self, text: str, k: int = 5) -> list[tuple[Report, float]]:
        """For a new report: search everything."""
        v = self.encoder.read([text], "query")[0]
        return [(self.reports[self.order[i]], float(self.vectors[i] @ v)) for i in nearest(v, self.vectors, k)]


def main() -> None:
    text = " ".join(sys.argv[1:]).strip()
    if len(text) < 10:
        raise SystemExit(__doc__)
    if not WEIGHTS.exists():
        print("There is no trained model in data/models, so this uses the untouched one.", file=sys.stderr)
    try:
        found = Search(load_reports(ROOT / "data/raw/vscode_2021q1"), WEIGHTS if WEIGHTS.exists() else None).find(text)
    except FileNotFoundError as error:
        raise SystemExit(f"Not set up yet: {error}. See 'Full setup' in the README.")
    except ModuleNotFoundError as error:
        raise SystemExit(f"{error.name} is missing. Run: uv run --group train samecause ...")
    for report, score in found:
        print(f"{score:.2f}  {report.title}\n      https://github.com/microsoft/vscode/issues/{report.number}")
