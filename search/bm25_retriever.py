"""BM25 lexical retriever
"""
from __future__ import annotations

from typing import List, Tuple, Optional

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from utils.utils import get_logger

logger = get_logger(__name__)


class BM25Retriever:
    def __init__(self, vector_store=None):
        self._vector_store = vector_store
        self._bm25 = None
        self._ids: List[str] = []
        self._docs: List[str] = []

    def _build_index(self):
        from rank_bm25 import BM25Okapi
        data = self._vector_store.get_all_documents()
        self._ids  = data.get("ids", [])
        self._docs = data.get("documents", [])

        if not self._docs:
            logger.warning("BM25: No documents in store yet.")
            self._bm25 = None
            return

        tokenized = [doc.lower().split() for doc in self._docs]
        self._bm25 = BM25Okapi(tokenized)
        logger.info(f"BM25 index built: {len(self._docs)} documents")

    def refresh(self):
        self._bm25 = None
        self._build_index()

    def search(self, query: str, top_k: int = config.BM25_TOP_K) -> List[Tuple[str, float]]:
        """Returns list of (chroma_id, bm25_score) sorted descending
        """
        if self._bm25 is None:
            self._build_index()
        if self._bm25 is None or not self._ids:
            return []

        tokenized_query = query.lower().split()
        scores = self._bm25.get_scores(tokenized_query)

        ranked = sorted(
            zip(self._ids, scores),
            key=lambda x: x[1],
            reverse=True,
        )
        return [(cid, score) for cid, score in ranked[:top_k] if score > 0]
