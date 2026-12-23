"""Place every report in 3D so that similar meanings sit close together (t-SNE). Writes web/map.json.

Usage: uv run --with scikit-learn scripts/make_map.py
"""
import json
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE

from samecause.cases import time_order
from samecause.data import load_reports
from samecause.embed import embed_cached

ROOT = Path(__file__).parents[1]
reports = load_reports(ROOT / "data/raw/vscode_2021q1")
order = time_order(reports)
vectors = embed_cached([f"search_document: {reports[n].title}\n{reports[n].body}" for n in order], ROOT / "data/cache/embeddings")
flat = PCA(50, random_state=0).fit_transform(vectors)
place = TSNE(3, perplexity=30, init="pca", random_state=0, max_iter=600, n_jobs=4).fit_transform(flat)
place -= place.mean(0)
place /= np.percentile(np.linalg.norm(place, axis=1), 98)
near = lambda space, i: set(np.argsort(((space - space[i]) ** 2).sum(1))[1:11])
sample = np.random.default_rng(0).choice(len(order), 300, replace=False)
print("nearest ten kept in 3D:", round(float(np.mean([len(near(vectors, i) & near(place, i)) / 10 for i in sample])), 2))
(ROOT / "web/map.json").write_text(json.dumps({"numbers": order, "titles": [reports[n].title[:110] for n in order],
                                               "places": np.round(place, 3).ravel().tolist()}))
