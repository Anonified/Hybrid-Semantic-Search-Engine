"""passage level highlighter to find the most query relevant sentence in a chunk and wrap it in <mark> tags
"""
from __future__ import annotations

import re
from typing import List

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.utils import get_logger

logger = get_logger(__name__)


def _split_sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if len(s.strip()) > 10]


def highlight_passage(query: str, document: str, max_chars: int = 300) -> str:
    if not document:
        return ""

    try:
        from sentence_transformers import util
        from embeddings.embedder import get_embedder

        sentences = _split_sentences(document)
        if not sentences:
            return _truncate_highlight(query, document, max_chars)

        embedder = get_embedder()
        sent_embs = embedder.encode(sentences)
        query_emb = embedder.encode_single(query)

        import numpy as np
        scores = np.dot(sent_embs, query_emb)
        best_idx = int(np.argmax(scores))
        best_sent = sentences[best_idx]

        context_parts = []
        for i in range(max(0, best_idx - 1), min(len(sentences), best_idx + 2)):
            if i == best_idx:
                context_parts.append(f"<mark>{_escape(sentences[i])}</mark>")
            else:
                context_parts.append(_escape(sentences[i]))

        snippet = " ".join(context_parts)
        if len(snippet) > max_chars * 2:
            snippet = snippet[: max_chars * 2] + "…"
        return snippet

    except Exception:
        return _truncate_highlight(query, document, max_chars)


def _truncate_highlight(query: str, document: str, max_chars: int) -> str:
    words = query.lower().split()
    lower_doc = document.lower()
    best_pos = 0
    for w in words:
        pos = lower_doc.find(w)
        if pos != -1:
            best_pos = max(0, pos - 60)
            break
    snippet = document[best_pos: best_pos + max_chars]
    if best_pos > 0:
        snippet = "…" + snippet
    if best_pos + max_chars < len(document):
        snippet += "…"
    return _escape(snippet)


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
    )
