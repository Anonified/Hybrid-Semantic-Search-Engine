"""search api routes
POST /api/search for full semantic + hybrid search with faceted filters
GET  /api/search/preview for fetch raw text preview for a file
"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from datetime import datetime
from typing import Optional, List, Dict, Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

import config
from embeddings.vector_store import VectorStore
from search.query_expander import expand_query
from search.hybrid_retriever import HybridRetriever
from search.reranker import rerank
from search.highlighter import highlight_passage
from crawler.extractors import extract_text

router = APIRouter()

_vector_store: VectorStore | None = None
_hybrid: HybridRetriever | None = None


def _get_hybrid() -> HybridRetriever:
    global _vector_store, _hybrid
    if _hybrid is None:
        _vector_store = VectorStore()
        _hybrid = HybridRetriever(_vector_store)
    return _hybrid



class SearchFilters(BaseModel):
    extension: Optional[str]   = None
    dir_scope: Optional[str]   = None
    date_from: Optional[str]   = None  
    date_to:   Optional[str]   = None


class SearchRequest(BaseModel):
    query:   str
    filters: SearchFilters = SearchFilters()
    top_k:   int = config.FINAL_TOP_K


class SearchResult(BaseModel):
    file_path:   str
    file_name:   str
    extension:   str
    size_bytes:  int
    mtime:       float
    chunk_index: int
    score:       float
    snippet:     str   


class SearchResponse(BaseModel):
    query:          str
    expanded_query: str
    results:        List[SearchResult]
    total:          int
    elapsed_ms:     float



@router.post("/search", response_model=SearchResponse)
async def search(req: SearchRequest):
    import time
    t0 = time.time()

    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    expanded = expand_query(req.query)

    where: Dict[str, Any] | None = None
    filters = req.filters
    if filters.extension:
        ext = filters.extension if filters.extension.startswith(".") else f".{filters.extension}"
        where = {"extension": ext}

    hybrid = _get_hybrid()
    # BM25 is built lazily on first search; only call refresh_bm25()
    # explicitly after a new indexing run (via the /api/index endpoint).

    candidates = hybrid.search(expanded, top_k=config.HYBRID_TOP_K, where_filter=where)
#date filter
    if filters.date_from or filters.date_to or filters.dir_scope:
        dt_from = datetime.fromisoformat(filters.date_from).timestamp() if filters.date_from else 0
        dt_to   = datetime.fromisoformat(filters.date_to).timestamp() if filters.date_to else float("inf")
        filtered = []
        for c in candidates:
            meta = c.get("metadata", {})
            if filters.dir_scope and not meta.get("file_path", "").startswith(filters.dir_scope):
                continue
            mtime = meta.get("mtime", 0)
            if not (dt_from <= mtime <= dt_to):
                continue
            filtered.append(c)
        candidates = filtered

    reranked = rerank(req.query, candidates, top_k=req.top_k)

    results = []
    for r in reranked:
        meta = r.get("metadata", {})
        fpath = meta.get("file_path", r.get("document", "")[:100])
        snippet = highlight_passage(req.query, r.get("document", ""))
        results.append(SearchResult(
            file_path   = fpath,
            file_name   = Path(fpath).name,
            extension   = meta.get("extension", ""),
            size_bytes  = int(meta.get("size_bytes", 0)),
            mtime       = float(meta.get("mtime", 0)),
            chunk_index = int(meta.get("chunk_index", 0)),
            score       = round(r.get("cross_score", r.get("rrf_score", r.get("score", 0))), 4),
            snippet     = snippet,
        ))

    elapsed = (time.time() - t0) * 1000
    return SearchResponse(
        query=req.query,
        expanded_query=expanded,
        results=results,
        total=len(results),
        elapsed_ms=round(elapsed, 1),
    )


@router.get("/search/preview")
async def preview(path: str, max_chars: int = 2000):
    """Return raw text preview of a file."""
    if not Path(path).exists():
        raise HTTPException(status_code=404, detail="File not found")
    try:
        text = extract_text(path) or ""
        return {"path": path, "preview": text[:max_chars]}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
