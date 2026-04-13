"""
Tests for embedding and vector store.
"""
import sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest


def test_embedder_returns_correct_shape():
    from embeddings.embedder import Embedder
    e = Embedder()
    texts = ["Hello world", "Machine learning is fascinating"]
    embs = e.encode(texts)
    assert embs.shape[0] == 2
    assert embs.shape[1] > 0  # embedding dimension


def test_embedder_similar_texts():
    from embeddings.embedder import Embedder
    e = Embedder()
    e1 = e.encode_single("apples and oranges are fruits")
    e2 = e.encode_single("fruits like apples and bananas")
    e3 = e.encode_single("financial quarterly budget report")
    # Similar sentences should have higher cosine similarity
    sim_12 = float(np.dot(e1, e2))
    sim_13 = float(np.dot(e1, e3))
    assert sim_12 > sim_13, "Similar sentences should have higher similarity"


def test_embedder_normalized():
    from embeddings.embedder import Embedder
    e = Embedder()
    emb = e.encode_single("test sentence")
    norm = float(np.linalg.norm(emb))
    assert abs(norm - 1.0) < 0.01, "Embeddings should be normalized"


def test_embedder_empty_list():
    from embeddings.embedder import Embedder
    e = Embedder()
    result = e.encode([])
    assert len(result) == 0
