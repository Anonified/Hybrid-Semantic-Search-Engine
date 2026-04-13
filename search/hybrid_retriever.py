"""combining the BM25 and semantic results via Reciprocal Rank Fusion(RRF)
"""
from __future__ import annotations

from typing import List, Dict, Any, Optional

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from embeddings.vector_store import VectorStore
from search.bm25_retriever import BM25Retriever
from search.semantic_retriever import SemanticRetriever
from utils.utils import get_logger

logger = get_logger(__name__)


def _rrf_score(rank: int, k: int = config.RRF_K) -> float:
    return 1.0 / (k + rank + 1)


class HybridRetriever:
    def __init__(self, vector_store: VectorStore):
        self.vs = vector_store
        self.bm25 = BM25Retriever(vector_store)
        self.semantic = SemanticRetriever(vector_store)
        self._bm25_built = False

    def refresh_bm25(self):
        self.bm25.refresh()
        self._bm25_built = True

    def search(
        self,
        query: str,
        top_k: int = config.HYBRID_TOP_K,
        where_filter: Optional[Dict] = None,
    ) -> List[Dict[str, Any]]:
        if not self._bm25_built:
            self.bm25.refresh()
            self._bm25_built = True

        bm25_results   = self.bm25.search(query, top_k=config.BM25_TOP_K)
        semantic_res   = self.semantic.search(query, top_k=config.SEMANTIC_TOP_K, where=where_filter)

        bm25_rank: Dict[str, int] = {cid: r for r, (cid, _) in enumerate(bm25_results)}
        sem_rank:  Dict[str, int] = {r["id"]: i for i, r in enumerate(semantic_res)}
        sem_meta:  Dict[str, Dict] = {r["id"]: r for r in semantic_res}

        all_ids = set(bm25_rank) | set(sem_rank)
        rrf_scores: Dict[str, float] = {}
        for cid in all_ids:
            score = 0.0
            if cid in bm25_rank:
                score += _rrf_score(bm25_rank[cid])
            if cid in sem_rank:
                score += _rrf_score(sem_rank[cid])
            rrf_scores[cid] = score

        ranked_ids = sorted(rrf_scores, key=lambda x: rrf_scores[x], reverse=True)[:top_k]

        results = []
        for cid in ranked_ids:
            if cid in sem_meta:
                entry = dict(sem_meta[cid])
            else:
                fetched = self.vs.collection.get(ids=[cid], include=["documents", "metadatas"])
                if not fetched["ids"]:
                    continue
                entry = {
                    "id":       cid,
                    "document": fetched["documents"][0],
                    "metadata": fetched["metadatas"][0],
                    "score":    0.0,
                }
            entry["rrf_score"] = rrf_scores[cid]
            results.append(entry)

        return results
