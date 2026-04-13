
from __future__ import annotations

import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Optional, Dict, Any, List

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from utils.utils import get_logger

logger = get_logger(__name__)

DDL = """
CREATE TABLE IF NOT EXISTS files (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    path        TEXT    UNIQUE NOT NULL,
    file_hash   TEXT    NOT NULL,
    mtime       REAL    NOT NULL,
    size_bytes  INTEGER NOT NULL,
    extension   TEXT    NOT NULL,
    indexed_at  REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id      INTEGER NOT NULL REFERENCES files(id) ON DELETE CASCADE,
    chunk_index  INTEGER NOT NULL,
    chroma_id    TEXT    UNIQUE NOT NULL,
    text_snippet TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_files_path ON files(path);
CREATE INDEX IF NOT EXISTS idx_chunks_file ON chunks(file_id);
CREATE INDEX IF NOT EXISTS idx_chunks_chroma ON chunks(chroma_id);
"""


class MetadataDB:
    def __init__(self, db_path: str = config.SQLITE_PATH):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _conn(self):
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
            con.commit()
        finally:
            con.close()

    def _init_db(self):
        with self._conn() as con:
            con.executescript(DDL)


    def upsert_file(
        self,
        path: str,
        file_hash: str,
        mtime: float,
        size_bytes: int,
        extension: str,
    ) -> int:
        with self._conn() as con:
            cur = con.execute(
                """
                INSERT INTO files(path, file_hash, mtime, size_bytes, extension, indexed_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(path) DO UPDATE SET
                    file_hash  = excluded.file_hash,
                    mtime      = excluded.mtime,
                    size_bytes = excluded.size_bytes,
                    indexed_at = excluded.indexed_at
                RETURNING id
                """,
                (path, file_hash, mtime, size_bytes, extension, time.time()),
            )
            row = cur.fetchone()
            if row:
                return row[0]
            cur2 = con.execute("SELECT id FROM files WHERE path = ?", (path,))
            return cur2.fetchone()[0]

    def get_file(self, path: str) -> Optional[Dict[str, Any]]:
        with self._conn() as con:
            row = con.execute(
                "SELECT * FROM files WHERE path = ?", (path,)
            ).fetchone()
            return dict(row) if row else None

    def delete_file(self, path: str):
        with self._conn() as con:
            con.execute("DELETE FROM files WHERE path = ?", (path,))

    def get_chroma_ids_for_file(self, path: str) -> List[str]:
        with self._conn() as con:
            rows = con.execute(
                """
                SELECT c.chroma_id FROM chunks c
                JOIN files f ON c.file_id = f.id
                WHERE f.path = ?
                """,
                (path,),
            ).fetchall()
            return [r[0] for r in rows]

    #chunking
    def add_chunks(self, file_id: int, chunk_chroma_pairs: List[tuple[int, str, str]]):
        """chunk_chroma_pairs: list of (chunk_index, chroma_id, text_snippet)"""
        with self._conn() as con:
            con.executemany(
                "INSERT OR REPLACE INTO chunks(file_id, chunk_index, chroma_id, text_snippet) VALUES (?,?,?,?)",
                [(file_id, ci, cid, snip) for ci, cid, snip in chunk_chroma_pairs],
            )

    def delete_chunks_for_file(self, path: str):
        """Deletes via CASCADE when file is deleted."""
        self.delete_file(path)

    def stats(self) -> Dict[str, int]:
        with self._conn() as con:
            n_files = con.execute("SELECT COUNT(*) FROM files").fetchone()[0]
            n_chunks = con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        return {"total_files": n_files, "total_chunks": n_chunks}

    def clear_all(self):
        """Delete all indexed data from SQLite (chunks cascade automatically)."""
        with self._conn() as con:
            con.execute("DELETE FROM chunks")
            con.execute("DELETE FROM files")
        logger.info("MetadataDB cleared.")

    def all_files(self) -> List[Dict[str, Any]]:
        with self._conn() as con:
            rows = con.execute("SELECT * FROM files ORDER BY indexed_at DESC").fetchall()
            return [dict(r) for r in rows]
