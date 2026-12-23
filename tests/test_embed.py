import numpy as np

from samecause.embed import embed_cached, fuse, nearest


def test_nearest_orders_by_similarity():
    past = np.array([[0, 1], [1, 0], [0.8, 0.6]])
    assert nearest(np.array([1, 0]), past, 2) == [1, 2]


def test_fuse_rewards_agreement():
    assert fuse([[1, 2, 3], [4, 2, 5]])[0] == 2


def test_cache_reuses_same_text_and_recomputes_changed_text(tmp_path):
    calls = []

    def fake(texts):
        calls.append(texts)
        return np.array([[len(t), 1] for t in texts], dtype=np.float32)

    first = embed_cached(["a", "bb", "ccc"], tmp_path, fake, batch=2)
    again = embed_cached(["a", "bb", "ccc"], tmp_path, fake, batch=2)
    assert (first == again).all() and len(calls) == 2
    embed_cached(["a", "bX", "ccc"], tmp_path, fake, batch=2)
    assert len(calls) == 3
