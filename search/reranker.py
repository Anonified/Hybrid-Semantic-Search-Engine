"""Cross-encoder reranker for precision improvement
"""
from __future__ import annotations

from typing import List, Dict, Any

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from utils.utils import get_logger

logger = get_logger(__name__)

_model = None


def _load_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import CrossEncoder
            logger.info(f"Loading cross-encoder: {config.RERANKER_MODEL}")
            _model = CrossEncoder(config.RERANKER_MODEL, max_length=512)
            logger.info("Cross-encoder loaded.")
        except Exception as exc:
            logger.warning(f"Cross-encoder load failed: {exc}. Skipping reranking.")
            _model = False
    return _model


def rerank(
    query: str,
    candidates: List[Dict[str, Any]],
    top_k: int = config.FINAL_TOP_K,
) -> List[Dict[str, Any]]:
    """rerank *candidates* using a cross-encoder
    Falls back to RRF score ordering if cross-encoder is unavailable
    """
    if not candidates:
        return []

    model = _load_model()

    if not model:
        return sorted(candidates, key=lambda x: x.get("rrf_score", 0), reverse=True)[:top_k]

    pairs = [(query, c["document"]) for c in candidates]
    try:
        scores = model.predict(pairs)
        for i, c in enumerate(candidates):
            c["cross_score"] = float(scores[i])
        return sorted(candidates, key=lambda x: x["cross_score"], reverse=True)[:top_k]
    except Exception as exc:
        logger.warning(f"Reranking failed: {exc}")
        return candidates[:top_k]
