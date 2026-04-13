""" api routes
POST /api/index for start indexing a directory (background task)
GET  /api/status for return index statistics
DELETE /api/index for remove a file from index
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from typing import Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from embeddings.indexer import Indexer
from embeddings.metadata_db import MetadataDB

router = APIRouter()

# Shared state
_indexer: Indexer | None = None
_indexing_state = {
    "running":        False,
    "current_file":   "",
    "indexed":        0,
    "total":          0,
    "last_error":     "",
}


def _get_indexer() -> Indexer:
    global _indexer
    if _indexer is None:
        _indexer = Indexer()
    return _indexer


#req model

class IndexRequest(BaseModel):
    directory:     str
    force_reindex: bool = False




@router.post("/index")
async def start_index(req: IndexRequest, background_tasks: BackgroundTasks):
    if _indexing_state["running"]:
        return {"status": "already_running", "message": "Indexing is already in progress"}

    if not Path(req.directory).exists():
        raise HTTPException(status_code=400, detail=f"Directory not found: {req.directory}")

    def _progress(indexed: int, total: int, current_file: str):
        _indexing_state["indexed"]      = indexed
        _indexing_state["total"]        = total
        _indexing_state["current_file"] = Path(current_file).name

    def _run():
        _indexing_state["running"]    = True
        _indexing_state["last_error"] = ""
        _indexing_state["indexed"]    = 0
        _indexing_state["total"]      = 0
        try:
            indexer = _get_indexer()
            indexer.index_directory(
                req.directory,
                force_reindex=req.force_reindex,
                progress_cb=_progress,
            )
        except Exception as exc:
            _indexing_state["last_error"] = str(exc)
        finally:
            _indexing_state["running"] = False

    background_tasks.add_task(_run)
    return {"status": "started", "directory": req.directory}


@router.get("/status")
async def status():
    db = MetadataDB()
    stats = db.stats()
    return {
        **stats,
        "indexing": _indexing_state["running"],
        "progress": {
            "indexed":      _indexing_state["indexed"],
            "total":        _indexing_state["total"],
            "current_file": _indexing_state["current_file"],
        },
        "last_error": _indexing_state["last_error"],
    }


@router.delete("/index")
async def remove_from_index(path: str):
    if not path:
        raise HTTPException(status_code=400, detail="Path required")
    indexer = _get_indexer()
    indexer.remove_file(path)
    return {"status": "removed", "path": path}


@router.delete("/index/all")
async def clear_entire_index():
    """Wipe ChromaDB vectors + SQLite metadata — full clean slate."""
    global _indexer
    if _indexing_state["running"]:
        raise HTTPException(status_code=409, detail="Cannot clear while indexing is in progress")
    try:
        indexer = _get_indexer()
        indexer.vs.clear_all()
        indexer.db.clear_all()
        # Reset BM25 state so next search rebuilds from empty corpus
        _indexer = None
        _indexing_state.update({"indexed": 0, "total": 0, "current_file": "", "last_error": ""})
        return {"status": "cleared", "message": "All indexed data has been removed."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
