"""
Search integration test: indexes a small document set, runs semantic search,
asserts relevant document appears in top results.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest


def make_test_corpus(tmp_path):
    docs = {
        "budget.txt":  "This document contains the quarterly budget analysis and financial report for Q3.",
        "recipe.txt":  "How to bake chocolate chip cookies. Mix flour, butter, sugar and chocolate chips.",
        "ml_notes.md": "Machine learning fundamentals: neural networks, gradient descent, backpropagation.",
        "travel.txt":  "Trip planning for Paris vacation. Hotels, flights, and tourist attractions.",
    }
    for name, content in docs.items():
        (tmp_path / name).write_text(content)
    return tmp_path


@pytest.fixture(scope="module")
def indexed_engine(tmp_path_factory):
    corpus = make_test_corpus(tmp_path_factory.mktemp("corpus"))
    db_dir = tmp_path_factory.mktemp("data")

    # Patch config paths to use temp dirs
    import config
    config.CHROMA_DIR = str(db_dir / "chroma")
    config.SQLITE_PATH = str(db_dir / "meta.db")

    from embeddings.indexer import Indexer
    indexer = Indexer()
    stats = indexer.index_directory(str(corpus))
    return indexer, str(corpus)


def test_semantic_search_budget(indexed_engine):
    import config
    from embeddings.vector_store import VectorStore
    from search.hybrid_retriever import HybridRetriever
    from search.reranker import rerank

    _, corpus_path = indexed_engine
    vs = VectorStore(config.CHROMA_DIR)
    hybrid = HybridRetriever(vs)

    candidates = hybrid.search("quarterly financial report", top_k=10)
    reranked = rerank("quarterly financial report", candidates, top_k=5)

    assert len(reranked) > 0
    top_paths = [r.get("metadata", {}).get("file_path", "") for r in reranked[:3]]
    assert any("budget" in p for p in top_paths), \
        f"Expected 'budget.txt' in top results, got: {top_paths}"


def test_semantic_search_ml(indexed_engine):
    import config
    from embeddings.vector_store import VectorStore
    from search.hybrid_retriever import HybridRetriever
    from search.reranker import rerank

    vs = VectorStore(config.CHROMA_DIR)
    hybrid = HybridRetriever(vs)

    candidates = hybrid.search("deep learning neural networks", top_k=10)
    reranked = rerank("deep learning neural networks", candidates, top_k=5)

    top_paths = [r.get("metadata", {}).get("file_path", "") for r in reranked[:3]]
    assert any("ml_notes" in p for p in top_paths), \
        f"Expected 'ml_notes.md' in top results, got: {top_paths}"
