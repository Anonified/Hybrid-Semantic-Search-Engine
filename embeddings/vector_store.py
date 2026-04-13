"""ChromaDB vector store for semantic search
"""
from __future__ import annotations

from typing import List, Dict, Any, Optional
import numpy as np

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from utils.utils import get_logger

logger = get_logger(__name__)

COLLECTION_NAME = "semantic_search"


class VectorStore:
    def __init__(self, persist_dir: str = config.CHROMA_DIR):
        self.persist_dir = persist_dir
        self._client = None
        self._collection = None

    def _init(self):
        if self._client is None:
            import chromadb
            Path(self.persist_dir).mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=self.persist_dir)
            self._collection = self._client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(f"ChromaDB ready at {self.persist_dir}")

    @property
    def collection(self):
        self._init()
        return self._collection

    def add(
        self,
        ids: List[str],
        embeddings: np.ndarray,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
    ):
        self._init()
        # ChromaDB generally expects lists of floats
        emb_list = [e.tolist() for e in embeddings]
        self._collection.add(
            ids=ids,
            embeddings=emb_list,
            documents=documents,
            metadatas=metadatas,
        )

    def query(
        self,
        query_embedding: np.ndarray,
        n_results: int = config.SEMANTIC_TOP_K,
        where: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        self._init()
        kwargs: Dict[str, Any] = {
            "query_embeddings": [query_embedding.tolist()],
            "n_results": min(n_results, self.count()),
            "include": ["documents", "metadatas", "distances", "embeddings"],
        }
        if where:
            kwargs["where"] = where
        if kwargs["n_results"] == 0:
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}
        return self._collection.query(**kwargs)

    def delete(self, ids: List[str]):
        if not ids:
            return
        self._init()
        self._collection.delete(ids=ids)

    def clear_all(self):
        """Drop and recreate the ChromaDB collection — wipes all vectors."""
        self._init()
        self._client.delete_collection(COLLECTION_NAME)
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("VectorStore collection cleared and recreated.")

    def count(self) -> int:
        self._init()
        return self._collection.count()

    def get_all_documents(self) -> Dict[str, Any]:
        """Fetch all stored docs (for BM25 corpus loading)."""
        self._init()
        if self.count() == 0:
            return {"ids": [], "documents": [], "metadatas": []}
        return self._collection.get(include=["documents", "metadatas"])
