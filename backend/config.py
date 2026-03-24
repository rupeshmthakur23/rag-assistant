"""
config.py — Central configuration for the RAG assistant.

All tuneable parameters live here. Environment variables override defaults.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ── Paths ────────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
CORPUS_DIR = BASE_DIR / "sample_corpus"
GENERATED_DIR = BASE_DIR / "generated"
INDEX_PATH = GENERATED_DIR / "faiss_index"
CHUNKS_PATH = GENERATED_DIR / "chunks.json"
EVAL_RESULTS_PATH = PROJECT_ROOT / "docs" / "evaluation_results.md"

# Ensure output dirs exist
GENERATED_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

# ── Chunking ─────────────────────────────────────────────────────────────────

CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "50"))

# ── Embedding ────────────────────────────────────────────────────────────────

EMBEDDING_MODEL: str = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)

# ── Retrieval ────────────────────────────────────────────────────────────────

TOP_K: int = int(os.getenv("TOP_K", "3"))

# ── Generation (Ollama) ──────────────────────────────────────────────────────

OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")
OLLAMA_TIMEOUT: int = int(os.getenv("OLLAMA_TIMEOUT", "120"))

# ── Optional: OpenAI fallback ────────────────────────────────────────────────
# Set OPENAI_API_KEY in .env to use OpenAI instead of Ollama.
# The system auto-detects: if OPENAI_API_KEY is set, it uses OpenAI;
# otherwise it falls back to Ollama.

OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")
OPENAI_CHAT_MODEL: str = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
OPENAI_EMBEDDING_MODEL: str = os.getenv(
    "OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"
)

USE_OPENAI: bool = OPENAI_API_KEY is not None and len(OPENAI_API_KEY) > 0

# ── API ──────────────────────────────────────────────────────────────────────

API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
API_PORT: int = int(os.getenv("API_PORT", "8000"))