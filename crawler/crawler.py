"""Recursive filesystem crawler
walks a directory tree, skips ignored dirs, checks sqlite for unchanged files,
and yields filerec objects for anything that needs indexing or reind
"""
from __future__ import annotations
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Generator
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
import config
from utils.utils import file_hash, get_mime_type, get_logger

logger = get_logger(__name__)


@dataclass
class FileRecord:
    path: str
    extension: str
    mime_type: str
    size_bytes: int
    mtime: float
    file_hash: str


def crawl(
    root_dir: str,
    metadata_db=None,          # optional for metadata
    force_reindex: bool = False,
) -> Generator[FileRecord, None, None]:
    """recursively walk into root_dir, getting the filerec for each indexable file
    If metadata_db is supplied, files whose hash isn't changed since the
    last index run are silently skipped (jus an incremental mode)
    """
    root = Path(root_dir).expanduser().resolve()
    if not root.exists():
        logger.warning(f"Crawl root does not exist: {root}")
        return

    max_bytes = config.MAX_FILE_SIZE_MB * 1024 * 1024

    for dirpath, dirnames, filenames in os.walk(root, topdown=True):
        dirnames[:] = [
            d for d in dirnames
            if d not in config.SKIP_DIRS and not d.startswith(".")
        ]

        for fname in filenames:
            fpath = Path(dirpath) / fname
            ext = fpath.suffix.lower()

            if ext not in config.ALL_SUPPORTED:
                continue

            try:
                stat = fpath.stat()
            except (PermissionError, OSError):
                continue

            if stat.st_size > max_bytes:
                logger.debug(f"Skipping large file: {fpath}")
                continue

            if stat.st_size == 0:
                continue

            try:
                fhash = file_hash(fpath)
            except (PermissionError, OSError):
                continue

            #incremental check
            if metadata_db and not force_reindex:
                existing = metadata_db.get_file(str(fpath))
                if existing and existing["file_hash"] == fhash:
                    logger.debug(f"Unchanged, skipping: {fpath.name}")
                    continue

            yield FileRecord(
                path=str(fpath),
                extension=ext,
                mime_type=get_mime_type(fpath),
                size_bytes=stat.st_size,
                mtime=stat.st_mtime,
                file_hash=fhash,
            )
