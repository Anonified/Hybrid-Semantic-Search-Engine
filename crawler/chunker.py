from __future__ import annotations
from dataclasses import dataclass
from typing import List
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
@dataclass
class Chunk:
    text: str
    file_path: str
    chunk_index: int
    start_char: int


def chunk_text(
    text: str,
    file_path: str,
    chunk_size: int = config.CHUNK_SIZE,
    overlap: int = config.CHUNK_OVERLAP,
) -> List[Chunk]:
    """for splitting text into overlapping character
    Returns an empty list for blank or very short text
    """
    text = text.strip()
    if not text:
        return []

    chunks: List[Chunk] = []
    start = 0
    idx = 0

    while start < len(text):
        end = start + chunk_size
        chunk_text_str = text[start:end]

        # to avoid tiny tail chunks (< 10% of chunk_size)
        if len(chunk_text_str) < max(20, chunk_size // 10) and chunks:
            # append remainder to the last chunk instead
            chunks[-1] = Chunk(
                text=chunks[-1].text + " " + chunk_text_str,
                file_path=file_path,
                chunk_index=chunks[-1].chunk_index,
                start_char=chunks[-1].start_char,
            )
            break

        chunks.append(Chunk(
            text=chunk_text_str,
            file_path=file_path,
            chunk_index=idx,
            start_char=start,
        ))
        start += chunk_size - overlap
        idx += 1

    return chunks
