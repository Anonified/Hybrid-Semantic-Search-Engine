"""sentence transformer embedding wrapper
for batching and model caching
"""
from __future__ import annotations
from typing import List
import numpy as np
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import config
from utils.utils import get_logger

logger = get_logger(__name__)


class Embedder:
    _instance = None  

    def __init__(self, model_name: str = config.EMBEDDING_MODEL):
        self.model_name = model_name
        self._model = None

    def _load(self):
        if self._model is None:
            logger.info(f"Loading embedding model: {self.model_name}")
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name)
            logger.info("Model loaded.")

    def encode(
        self,
        texts: List[str],
        batch_size: int = config.BATCH_SIZE,
        show_progress: bool = False,
    ) -> np.ndarray:
        """encode a list of texts into dense embeddings
        Returns an ndarray of shape (len(texts), embedding_dim)
        """
        self._load()
        if not texts:
            return np.array([])
        embeddings = self._model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=show_progress,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        return embeddings

    def encode_single(self, text: str) -> np.ndarray:
        return self.encode([text])[0]


_default_embedder: Embedder | None = None


def get_embedder() -> Embedder:
    global _default_embedder
    if _default_embedder is None:
        _default_embedder = Embedder()
    return _default_embedder
