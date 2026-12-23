"""Search by meaning: turn each report into a vector, then find the nearest earlier ones."""
import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np

MODEL = "nomic-embed-text"
MAX_CHARS = 6000  # the server also trims to the model's own limit


def embed(texts: list[str], url: str = "http://localhost:11434/api/embed") -> np.ndarray:
    body = json.dumps({"model": MODEL, "input": texts, "truncate": True}).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=300) as response:
        vectors = np.array(json.load(response)["embeddings"], dtype=np.float32)
    if len(vectors) != len(texts):
        raise ValueError(f"asked for {len(texts)} vectors, got {len(vectors)}")
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def embed_cached(texts: list[str], folder: Path, embedder=embed, batch: int = 64) -> np.ndarray:
    """Save each batch, named by model and content. A stopped run resumes, and changed text is never served stale."""
    folder.mkdir(parents=True, exist_ok=True)
    parts = []
    for i in range(0, len(texts), batch):
        chunk = [t[:MAX_CHARS] for t in texts[i:i + batch]]
        key = hashlib.sha256(json.dumps([MODEL, chunk]).encode()).hexdigest()[:24]
        file = folder / f"{key}.npy"
        if not file.exists():
            temporary = folder / f"{key}.tmp.npy"
            np.save(temporary, embedder(chunk))
            temporary.rename(file)
        parts.append(np.load(file))
    return np.vstack(parts)


def nearest(query: np.ndarray, past: np.ndarray, k: int) -> list[int]:
    """Row numbers of the k most similar vectors, best first."""
    return np.argsort(-(past @ query), kind="stable")[:k].tolist()


def fuse(rankings: list[list[int]], k: int = 50, damping: int = 60) -> list[int]:
    """Reciprocal rank fusion: each list votes 1/(60 + place), so reports ranked well by both rise."""
    votes: dict[int, float] = {}
    for ranking in rankings:
        for place, doc in enumerate(ranking, 1):
            votes[doc] = votes.get(doc, 0) + 1 / (damping + place)
    return sorted(votes, key=lambda d: (-votes[d], d))[:k]
