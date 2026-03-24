"""
utils.py — Shared utilities for file loading and text chunking.
"""

import hashlib
import re
from pathlib import Path


def load_text_file(path: Path) -> str:
    """Read a plain text or markdown file."""
    return path.read_text(encoding="utf-8")


def load_pdf_file(path: Path) -> str:
    """Extract text from a PDF using PyPDF2. Returns empty string on failure."""
    try:
        from PyPDF2 import PdfReader

        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)
    except ImportError:
        print(
            "⚠ PyPDF2 not installed. Skipping PDF. "
            "Install with: pip install PyPDF2"
        )
        return ""
    except Exception as e:
        print(f"⚠ Failed to read {path.name}: {e}")
        return ""


def load_file(path: Path) -> str:
    """Load a file based on extension."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        return load_pdf_file(path)
    if ext in {".txt", ".md", ".markdown", ".rst", ".text"}:
        return load_text_file(path)
    print(f"⚠ Unsupported file type: {ext} ({path.name})")
    return ""


def chunk_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> list[str]:
    """
    Split text into overlapping chunks using a recursive character strategy.

    Tries to split on paragraph breaks, then sentences, then words, then chars.
    This mirrors RecursiveCharacterTextSplitter's behaviour without requiring
    a heavy framework dependency.
    """
    if len(text) <= chunk_size:
        return [text.strip()] if text.strip() else []

    separators = ["\n\n", "\n", ". ", " ", ""]
    chunks: list[str] = []

    def _split(txt: str, seps: list[str]) -> list[str]:
        if not seps:
            # Character-level fallback
            pieces = []
            for i in range(0, len(txt), chunk_size - chunk_overlap):
                pieces.append(txt[i : i + chunk_size])
            return pieces

        sep = seps[0]
        parts = txt.split(sep) if sep else list(txt)
        result: list[str] = []
        current = ""

        for part in parts:
            candidate = (current + sep + part) if current else part
            if len(candidate) <= chunk_size:
                current = candidate
            else:
                if current:
                    result.append(current)
                if len(part) > chunk_size:
                    result.extend(_split(part, seps[1:]))
                else:
                    current = part
                    continue
                current = ""
        if current:
            result.append(current)
        return result

    raw_chunks = _split(text, separators)

    # Apply overlap by prepending the tail of the previous chunk
    for i, chunk in enumerate(raw_chunks):
        if i > 0 and chunk_overlap > 0:
            prev_tail = raw_chunks[i - 1][-chunk_overlap:]
            chunk = prev_tail + chunk
        stripped = chunk.strip()
        if stripped:
            chunks.append(stripped)

    return chunks


def stable_hash(text: str) -> str:
    """Deterministic short hash for deduplication."""
    return hashlib.md5(text.encode()).hexdigest()[:10]


def clean_whitespace(text: str) -> str:
    """Collapse excessive whitespace while preserving paragraph breaks."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
