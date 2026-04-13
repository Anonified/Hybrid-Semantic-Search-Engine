"""dense semantic retriever using ChromaDB vector similarity
"""
from __future__ import annotations

from typing import List, Dict, Any, Optional, Tuple

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from embeddings.embedder import get_embedder
from embeddings.vector_store import VectorStore
from utils.utils import get_logger

logger = get_logger(__name__)


class SemanticRetriever:
    def __init__(self, vector_store: VectorStore):
        self.vs = vector_store
        self.embedder = get_embedder()

    def search(
        self,
        query: str,
        top_k: int = config.SEMANTIC_TOP_K,
        where: Optional[Dict] = None,
        min_score: float = config.SEMANTIC_MIN_SCORE,
    ) -> List[Dict[str, Any]]:
        """Embed *query* and return top-k results from ChromaDB
        Each result: {id, document, metadata, distance, score}
        """
        if self.vs.count() == 0:
            return []

        qvec = self.embedder.encode_single(query)
        results = self.vs.query(qvec, n_results=top_k, where=where)

        output = []
        ids        = results["ids"][0]
        docs       = results["documents"][0]
        metas      = results["metadatas"][0]
        distances  = results["distances"][0]

        for cid, doc, meta, dist in zip(ids, docs, metas, distances):
            # ChromaDB cosine distance is in [0, 2]; normalise to [0, 1]
            score = 1.0 - (dist / 2.0)
            if score < min_score:
                continue
            output.append({
                "id":       cid,
                "document": doc,
                "metadata": meta,
                "distance": dist,
                "score":    score,
            })

        return output
