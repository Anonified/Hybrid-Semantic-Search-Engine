<div align="center">

<h1>🔍 Semantic Search Engine</h1>

<p><strong>AI-powered, fully local file system search that understands the <em>meaning</em> of your files — not just keywords.</strong></p>

<p>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue?style=flat-square&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-backend-009688?style=flat-square&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/ChromaDB-vector%20store-FF6B35?style=flat-square" />
  <img src="https://img.shields.io/badge/offline-100%25%20private-4CAF50?style=flat-square&logo=lock&logoColor=white" />
  <img src="https://img.shields.io/badge/license-MIT-lightgrey?style=flat-square" />
</p>

<p>
  Search for <code>"quarterly budget"</code> and find <code>Q3_final_v2.xlsx</code>.<br/>
  No internet required. No API keys. Zero telemetry.
</p>

</div>

---

## ✨ What Makes This Different

Unlike `grep` or Spotlight that match exact words, this engine understands **semantic meaning**:

- 🧠 **Ask in plain English** — "meeting notes from last week", "invoice payment receipt"
- 📄 **Searches inside files** — not filenames, the actual content
- 🔀 **Hybrid retrieval** — combines neural embeddings + BM25 for precision + recall
- ⚡ **Fast re-ranking** — cross-encoder model for final result ordering
- 🔒 **100% local** — everything runs on your machine

---

## 🚀 Quick Start

### 1. Install

```bash
git clone https://github.com/Anonified/Hybrid-Semantic-Search-Engine
cd Hybrid-Semantic-Search-Engine
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

> **Optional:** Install [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) for image text extraction (`.png`, `.jpg`).

### 2. Launch the Web UI

```bash
python run.py
# → Open http://localhost:8000
```

### 3. Or use the CLI

```bash
# Index a folder
python -m cli index ~/Documents

# Search semantically
python -m cli search "machine learning research"

# Check what's indexed
python -m cli status
```

---

## 🖥 Web Interface

A premium dark glassmorphism UI with:

- **Natural language search bar** with keyboard shortcut `⌘K`
- **Faceted filters** — file type, date range, directory scope
- **Result cards** with highlighted matching passages and relevance score bars
- **File preview modal** — read file content without leaving the browser
- **Index Directory** — trigger indexing from the UI with live progress bar
- **Clear Index** — wipe all stored data with a single click (with confirmation)

---

## 💻 CLI Reference

The CLI provides full feature parity with the web UI, fully usable in scripts and pipelines.

```bash
python -m cli [COMMAND] [OPTIONS]
```

| Command | Description | Example |
|---------|-------------|---------|
| `index` | Crawl & embed a directory | `python -m cli index ~/Documents` |
| `search` | Natural language search | `python -m cli search "budget report"` |
| `preview` | Read a file's text content | `python -m cli preview ./report.pdf` |
| `status` | Show index statistics | `python -m cli status` |
| `watch` | Live incremental indexing | `python -m cli watch ~/Documents` |
| `clear` | Wipe all indexed data | `python -m cli clear` |

### Command Details

#### `index`
```bash
python -m cli index <directory> [--force]
```
- `--force` / `-f` — Re-embed all files even if unchanged

#### `search`
```bash
python -m cli search <query> [--top N] [--ext .pdf]
```
- `--top` / `-n` — Number of results (default: 10)
- `--ext` / `-e` — Filter by file extension

#### `preview`
```bash
python -m cli preview <path> [--max CHARS]
```
- `--max` / `-m` — Max characters to display (default: 3000)
- Code files get **syntax highlighting** with line numbers automatically
- Works with PDF, DOCX, PPTX, XLSX, TXT, Markdown, and all code formats

#### `watch`
```bash
python -m cli watch <directory>
```
- Monitors filesystem events in real-time (create / modify / delete)
- Automatically re-indexes changed files without re-indexing everything

#### `clear`
```bash
python -m cli clear
```
- Prompts for confirmation before wiping
- Deletes both ChromaDB vectors and SQLite metadata

---

##  Architecture

```
semantic-search-engine/
├── config.py                   # Global settings & thresholds
├── run.py                      # Web server entry point
│
├── crawler/                    # File discovery & text extraction
│   ├── crawler.py              # Recursive FS walker with hash-based skipping
│   ├── extractors.py           # PDF · DOCX · PPTX · XLSX · code · OCR
│   ├── chunker.py              # Sliding-window text chunker (512 chars, 64 overlap)
│   └── watcher.py              # Watchdog live filesystem monitor
│
├── embeddings/                 # Embedding pipeline
│   ├── embedder.py             # Sentence-Transformers (all-MiniLM-L6-v2)
│   ├── vector_store.py         # ChromaDB persistent vector store
│   ├── metadata_db.py          # SQLite — file hashes, mtimes, chunk mapping
│   └── indexer.py              # Crawl → Extract → Chunk → Embed → Store
│
├── search/                     # Retrieval & ranking pipeline
│   ├── query_expander.py       # WordNet synonym & hypernym expansion
│   ├── bm25_retriever.py       # BM25Okapi lexical retrieval (rank_bm25)
│   ├── semantic_retriever.py   # Dense cosine similarity (ChromaDB) + score threshold
│   ├── hybrid_retriever.py     # Reciprocal Rank Fusion (RRF, k=60)
│   ├── reranker.py             # Cross-encoder reranker (ms-marco-MiniLM-L-6-v2)
│   └── highlighter.py          # Passage-level <mark> snippet extraction
│
├── api/                        # FastAPI REST backend
│   ├── app.py                  # App factory + static file serving
│   └── routes/
│       ├── search.py           # POST /api/search · GET /api/search/preview
│       └── index.py            # POST /api/index · GET /api/status · DELETE /api/index/all
│
├── frontend/                   # Web UI (Vanilla JS + CSS)
│   ├── index.html
│   ├── styles.css              # Dark glassmorphism design system
│   └── app.js                  # Search, filters, modals, result rendering
│
├── cli/                        # Terminal interface (Typer + Rich)
│   ├── main.py                 # All CLI commands
│   └── __main__.py             # Entry point for `python -m cli`
│
└── data/                       # Auto-created on first run
    ├── chroma_db/              # Vector embeddings (persistent)
    └── metadata.db             # SQLite file index
```

### Search Pipeline

```
User Query
    │
    ▼
Query Expansion (WordNet synonyms + hypernyms)
    │
    ├──────────────────────────────────┐
    ▼                                  ▼
BM25 Lexical Retrieval           Semantic Vector Search
(rank_bm25, top-30)              (ChromaDB cosine, top-30)
    │                                  │
    └──────────┬───────────────────────┘
               ▼
    Reciprocal Rank Fusion (RRF)
    (combined top-20 candidates)
               │
               ▼
    Cross-Encoder Reranker
    (ms-marco-MiniLM-L-6-v2)
               │
               ▼
    Top-10 Results with highlighted snippets
```

---

## 🔧 Configuration

All tuneable settings are in [`config.py`](./config.py):

| Setting | Default | Description |
|---------|---------|-------------|
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence embedding model |
| `RERANKER_MODEL` | `ms-marco-MiniLM-L-6-v2` | Cross-encoder model |
| `CHUNK_SIZE` | `512` | Characters per chunk |
| `CHUNK_OVERLAP` | `64` | Overlap between chunks |
| `BM25_TOP_K` | `30` | BM25 candidates retrieved |
| `SEMANTIC_TOP_K` | `30` | Semantic candidates retrieved |
| `HYBRID_TOP_K` | `20` | Candidates passed to reranker |
| `FINAL_TOP_K` | `10` | Results returned to user |
| `SEMANTIC_MIN_SCORE` | `0.25` | Min cosine similarity threshold (0–1) |
| `RRF_K` | `60` | RRF fusion constant |
| `MAX_FILE_SIZE_MB` | `50` | Files larger than this are skipped |

> **Tip:** If you're seeing too many irrelevant results, raise `SEMANTIC_MIN_SCORE` to `0.30–0.35`. If valid queries return too few results, lower it to `0.20`.

---

## 📂 Supported File Formats

| Category | Extensions |
|----------|------------|
| **Documents** | `.pdf`, `.docx`, `.doc`, `.pptx`, `.xlsx`, `.xls` |
| **Text** | `.txt`, `.md`, `.csv`, `.log`, `.rst` |
| **Config / Data** | `.json`, `.yaml`, `.yml`, `.xml`, `.toml`, `.ini`, `.cfg` |
| **Code** | `.py`, `.js`, `.ts`, `.java`, `.cpp`, `.c`, `.go`, `.rs`, `.rb`, `.php`, `.sh`, `.sql` |
| **Images** | `.png`, `.jpg`, `.jpeg`, `.bmp`, `.tiff` *(requires Tesseract)* |

---

## 🌐 REST API

### `POST /api/search`

```json
{
  "query": "machine learning notes",
  "top_k": 10,
  "filters": {
    "extension": ".pdf",
    "dir_scope": "/Users/you/Documents",
    "date_from": "2024-01-01",
    "date_to": "2025-12-31"
  }
}
```

### `GET /api/search/preview?path=<filepath>`

Returns the raw text preview of any indexed file (up to 2000 chars by default).

### `POST /api/index`

```json
{ "directory": "/Users/you/Documents", "force_reindex": false }
```

### `GET /api/status`

Returns total files indexed, chunk count, vector count, and live indexing progress.

### `DELETE /api/index/all`

Wipes ChromaDB collection and SQLite metadata — full clean slate.

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| [sentence-transformers](https://www.sbert.net/) | Local embedding & reranking models |
| [chromadb](https://www.trychroma.com/) | Persistent local vector database |
| [rank-bm25](https://github.com/dorianbrown/rank_bm25) | BM25 lexical retrieval |
| [fastapi](https://fastapi.tiangolo.com/) + uvicorn | REST API & static file serving |
| [typer](https://typer.tiangolo.com/) + [rich](https://rich.readthedocs.io/) | Beautiful CLI |
| [watchdog](https://github.com/gorakhargosh/watchdog) | Live filesystem monitoring |
| [PyMuPDF](https://pymupdf.readthedocs.io/) | PDF text extraction |
| python-docx · python-pptx · openpyxl | Office document parsing |
| [nltk](https://www.nltk.org/) | WordNet query expansion |

---

## 🧪 Tests

```bash
python -m pytest tests/ -v
```

| Test File | Coverage |
|-----------|----------|
| `test_crawler.py` | File discovery, extraction per format |
| `test_embedder.py` | Cosine similarity between related sentences |
| `test_search.py` | End-to-end index + query + ranking |

---

## 🛡️ Privacy

| Property | Status |
|----------|--------|
| Internet access required | ❌ None after first model download |
| Data sent to cloud | ❌ Never |
| API keys needed | ❌ None |
| Model storage | `~/.cache/huggingface/` (downloaded once) |
| Index storage | `./data/` (local, deletable anytime) |

---

## 📄 License

MIT © 2025 — Free to use, modify, and distribute.

---

<div align="center">
<sub>Built with ❤️ using Sentence-Transformers, ChromaDB, FastAPI, and Rich</sub>
</div>
