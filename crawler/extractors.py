"""multi-format text extractor
Returns plain text for any supported file type
"""
from __future__ import annotations
import io
from pathlib import Path
from typing import Optional
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
import config
from utils.utils import get_logger

logger = get_logger(__name__)


def extract_text(path: str) -> Optional[str]:
    """extract text content from *path*.
    Returns ``None`` if extraction fails or file type is unsupported
    """
    ext = Path(path).suffix.lower()

    try:
        if ext in config.TEXT_EXTENSIONS | config.CODE_EXTENSIONS:
            return _extract_plain(path)
        elif ext == ".pdf":
            return _extract_pdf(path)
        elif ext == ".docx":
            return _extract_docx(path)
        elif ext == ".pptx":
            return _extract_pptx(path)
        elif ext in {".xlsx", ".xls"}:
            return _extract_xlsx(path)
        elif ext in config.IMAGE_EXTENSIONS:
            return _extract_image_ocr(path)
        else:
            return None
    except Exception as exc:
        logger.warning(f"Extraction failed for {path}: {exc}")
        return None

#for plain text
def _extract_plain(path: str) -> str:
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            with open(path, "r", encoding=enc, errors="replace") as f:
                return f.read()
        except Exception:
            continue
    return ""


# for pdf
def _extract_pdf(path: str) -> str:
    try:
        import fitz  #PyMuPDF
        doc = fitz.open(path)
        parts = []
        for page in doc:
            parts.append(page.get_text())
        doc.close()
        return "\n".join(parts)
    except ImportError:
        logger.warning("PyMuPDF not installed. Cannot extract PDF.")
        return ""


#for doc
def _extract_docx(path: str) -> str:
    try:
        from docx import Document
        doc = Document(path)
        return "\n".join(para.text for para in doc.paragraphs if para.text.strip())
    except ImportError:
        logger.warning("python-docx not installed. Cannot extract DOCX.")
        return ""


#for ppt
def _extract_pptx(path: str) -> str:
    try:
        from pptx import Presentation
        prs = Presentation(path)
        parts = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    parts.append(shape.text)
        return "\n".join(parts)
    except ImportError:
        logger.warning("python-pptx not installed. Cannot extract PPTX.")
        return ""


#for excel
def _extract_xlsx(path: str) -> str:
    try:
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        parts = []
        for sheet in wb.worksheets:
            for row in sheet.iter_rows(values_only=True):
                row_text = " | ".join(str(c) for c in row if c is not None)
                if row_text.strip():
                    parts.append(row_text)
        wb.close()
        return "\n".join(parts)
    except ImportError:
        logger.warning("openpyxl not installed. Cannot extract XLSX.")
        return ""


#for image(using tesseract)
def _extract_image_ocr(path: str) -> str:
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(path)
        return pytesseract.image_to_string(img)
    except ImportError:
        logger.debug("pytesseract/Pillow not installed. Skipping image OCR.")
        return ""
    except Exception as exc:
        logger.debug(f"OCR failed for {path}: {exc}")
        return ""
