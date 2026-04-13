"""
Tests for crawler and extractor modules.
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

from crawler.crawler import crawl, FileRecord
from crawler.extractors import extract_text
from crawler.chunker import chunk_text


def make_tmp_dir_with_files():
    tmp = tempfile.mkdtemp()
    (Path(tmp) / "hello.txt").write_text("This is a test document about budgets and finance.")
    (Path(tmp) / "code.py").write_text("def fibonacci(n):\n    return n if n <= 1 else fibonacci(n-1) + fibonacci(n-2)")
    (Path(tmp) / "notes.md").write_text("# Machine Learning Notes\n\nNeural networks learn representations from data.")
    return tmp


def test_crawl_discovers_files():
    tmp = make_tmp_dir_with_files()
    records = list(crawl(tmp))
    paths = [r.path for r in records]
    assert any("hello.txt" in p for p in paths)
    assert any("code.py" in p for p in paths)
    assert any("notes.md" in p for p in paths)


def test_crawl_skips_large_files(tmp_path, monkeypatch):
    import config
    monkeypatch.setattr(config, "MAX_FILE_SIZE_MB", 0)
    f = tmp_path / "big.txt"
    f.write_text("x" * 1000)
    records = list(crawl(str(tmp_path)))
    assert len(records) == 0


def test_file_record_fields():
    tmp = make_tmp_dir_with_files()
    records = list(crawl(tmp))
    for r in records:
        assert isinstance(r, FileRecord)
        assert os.path.exists(r.path)
        assert r.extension.startswith(".")
        assert r.size_bytes > 0
        assert r.file_hash != ""


def test_extract_text_txt():
    tmp = tempfile.mktemp(suffix=".txt")
    Path(tmp).write_text("Hello semantic world!")
    text = extract_text(tmp)
    assert "Hello" in text
    assert "semantic" in text


def test_extract_text_py():
    tmp = tempfile.mktemp(suffix=".py")
    Path(tmp).write_text("print('hello world')")
    text = extract_text(tmp)
    assert "hello world" in text


def test_chunk_text_basic():
    text = "A" * 1000
    chunks = chunk_text(text, "/tmp/test.txt", chunk_size=100, overlap=10)
    assert len(chunks) > 1
    for c in chunks:
        assert c.file_path == "/tmp/test.txt"
        assert len(c.text) > 0


def test_chunk_text_empty():
    chunks = chunk_text("", "/tmp/test.txt")
    assert chunks == []


def test_chunk_text_short():
    text = "Short text."
    chunks = chunk_text(text, "/tmp/test.txt", chunk_size=512)
    assert len(chunks) == 1
    assert "Short text" in chunks[0].text
