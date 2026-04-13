"""
 flow : Crawler -> Extractor ->Chunker -> Embedder -> VectorStore + MetadataDB
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Callable, Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from crawler.crawler import crawl, FileRecord
from crawler.extractors import extract_text
from crawler.chunker import chunk_text
from embeddings.embedder import get_embedder
from embeddings.vector_store import VectorStore
from embeddings.metadata_db import MetadataDB
from utils.utils import get_logger

logger = get_logger(__name__)


class Indexer:
    def __init__(self):
        self.db = MetadataDB()
        self.vs = VectorStore()
        self.embedder = get_embedder()

    def index_directory(
        self,
        root_dir: str,
        force_reindex: bool = False,
        progress_cb: Optional[Callable[[int, int, str], None]] = None,
    ) -> dict:
        """Index all supported files under *root_dir*
        *progress_cb(indexed, total_discovered_so_far, current_file)* is called after each file
        Returns stats dict
        """
        logger.info(f"Starting index: {root_dir}")
        indexed = 0
        failed  = 0
        skipped = 0

        file_records = list(crawl(root_dir, self.db, force_reindex=force_reindex))
        total = len(file_records)
        logger.info(f"Discovered {total} files to process")

        for i, record in enumerate(file_records):
            try:
                self._index_file(record)
                indexed += 1
            except Exception as exc:
                logger.warning(f"Failed to index {record.path}: {exc}")
                failed += 1

            if progress_cb:
                progress_cb(i + 1, total, record.path)

        stats = {"indexed": indexed, "failed": failed, "skipped": skipped, "total": total}
        logger.info(f"Indexing complete: {stats}")
        return stats

    def _index_file(self, record: FileRecord):
        """Extract, chunk, embed, and store a single file."""
        #remove old chunks first (in case of re-index)
        old_ids = self.db.get_chroma_ids_for_file(record.path)
        if old_ids:
            self.vs.delete(old_ids)
            self.db.delete_file(record.path)

        text = extract_text(record.path)
        if not text or not text.strip():
            logger.debug(f"No text extracted from {record.path}")
            return

        chunks = chunk_text(text, record.path)
        if not chunks:
            return

        file_id = self.db.upsert_file(
            path       = record.path,
            file_hash  = record.file_hash,
            mtime      = record.mtime,
            size_bytes = record.size_bytes,
            extension  = record.extension,
        )

        chunk_texts  = [c.text for c in chunks]
        embeddings   = self.embedder.encode(chunk_texts)

        chroma_ids   = [str(uuid.uuid4()) for _ in chunks]
        metadatas    = [
            {
                "file_path":   record.path,
                "extension":   record.extension,
                "chunk_index": c.chunk_index,
                "start_char":  c.start_char,
                "mtime":       record.mtime,
                "size_bytes":  record.size_bytes,
            }
            for c in chunks
        ]

        self.vs.add(chroma_ids, embeddings, chunk_texts, metadatas)

        snippet_pairs = [
            (c.chunk_index, chroma_ids[j], c.text[:200])
            for j, c in enumerate(chunks)
        ]
        self.db.add_chunks(file_id, snippet_pairs)
        logger.debug(f"Indexed {len(chunks)} chunks from {Path(record.path).name}")

    def remove_file(self, path: str):
        """Remove a deleted file from the index."""
        ids = self.db.get_chroma_ids_for_file(path)
        if ids:
            self.vs.delete(ids)
        self.db.delete_file(path)
        logger.info(f"Removed from index: {path}")

    def stats(self) -> dict:
        db_stats = self.db.stats()
        db_stats["vector_count"] = self.vs.count()
        return db_stats
