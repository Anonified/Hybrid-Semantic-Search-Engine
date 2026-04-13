"""configs"""
import os
from pathlib import Path

# base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

CHROMA_DIR = str(DATA_DIR / "chroma_db")
SQLITE_PATH = str(DATA_DIR / "metadata.db")


EMBEDDING_MODEL = "all-MiniLM-L6-v2"
RERANKER_MODEL  = "cross-encoder/ms-marco-MiniLM-L-6-v2"


CHUNK_SIZE    = 512   # characters
CHUNK_OVERLAP = 64    # characters


BM25_TOP_K      = 30
SEMANTIC_TOP_K  = 30
HYBRID_TOP_K    = 20   # candidates sent to reranker
FINAL_TOP_K     = 10   # results returned to user
RRF_K           = 60   # RRF constant
SEMANTIC_MIN_SCORE = 0.25  # drop results below this cosine similarity (0–1)


BATCH_SIZE = 64   # embeddings per batch


TEXT_EXTENSIONS  = {".txt", ".md", ".csv", ".log", ".rst", ".yaml", ".yml",
                    ".json", ".xml", ".html", ".htm", ".ini", ".cfg", ".toml"}
CODE_EXTENSIONS  = {".py", ".js", ".ts", ".java", ".cpp", ".c", ".h", ".cs",
                    ".go", ".rs", ".rb", ".php", ".sh", ".bat", ".r", ".sql"}
OFFICE_EXTENSIONS = {".pdf", ".docx", ".pptx", ".xlsx", ".doc", ".xls"}
IMAGE_EXTENSIONS  = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif"}

ALL_SUPPORTED = TEXT_EXTENSIONS | CODE_EXTENSIONS | OFFICE_EXTENSIONS | IMAGE_EXTENSIONS


SKIP_DIRS = {
    ".git", ".hg", ".svn", "__pycache__", "node_modules",
    ".venv", "venv", "env", ".env", "dist", "build",
    ".DS_Store", "Thumbs.db", "chroma_db",
}


MAX_FILE_SIZE_MB = 50   # skip files larger than this
