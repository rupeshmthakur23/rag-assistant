"""
ingest.py — Document ingestion pipeline.

Loads files from the corpus directory, chunks them, computes embeddings,
builds a FAISS index, and persists everything to disk.

Usage:
    python -m backend.ingest                  # ingest sample_corpus/
    python -m backend.ingest /path/to/docs    # ingest custom directory
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

from backend.config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    CHUNKS_PATH,
    CORPUS_DIR,
    EMBEDDING_MODEL,
    INDEX_PATH,
    OPENAI_API_KEY,
    OPENAI_EMBEDDING_MODEL,
    USE_OPENAI,
)
from backend.utils import chunk_text, clean_whitespace, load_file, stable_hash


# ── Embedding helpers ────────────────────────────────────────────────────────


def _get_local_embeddings(texts: list[str]) -> np.ndarray:
    """Embed texts using sentence-transformers (local, free)."""
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(EMBEDDING_MODEL)
    embeddings = model.encode(texts, show_progress_bar=True, batch_size=64)
    return np.array(embeddings, dtype=np.float32)


def _get_openai_embeddings(texts: list[str]) -> np.ndarray:
    """Embed texts using OpenAI API (requires OPENAI_API_KEY)."""
    import openai

    client = openai.OpenAI(api_key=OPENAI_API_KEY)
    all_embeddings = []

    # Batch in groups of 100 (OpenAI limit is 2048 but 100 is safe)
    batch_size = 100
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.embeddings.create(
            model=OPENAI_EMBEDDING_MODEL,
            input=batch,
        )
        batch_embeddings = [item.embedding for item in response.data]
        all_embeddings.extend(batch_embeddings)

    return np.array(all_embeddings, dtype=np.float32)


def get_embeddings(texts: list[str]) -> np.ndarray:
    """Route to OpenAI or local embeddings based on config."""
    if USE_OPENAI:
        print(f"  Using OpenAI embeddings ({OPENAI_EMBEDDING_MODEL})")
        return _get_openai_embeddings(texts)
    else:
        print(f"  Using local embeddings ({EMBEDDING_MODEL})")
        return _get_local_embeddings(texts)


# ── FAISS index ──────────────────────────────────────────────────────────────


def build_faiss_index(embeddings: np.ndarray) -> "faiss.IndexFlatL2":
    """Build a flat L2 FAISS index from embedding vectors."""
    import faiss

    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(embeddings)
    return index


def save_index(index: "faiss.IndexFlatL2", path: Path) -> None:
    """Persist FAISS index to disk."""
    import faiss

    path.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(path))
    print(f"  Index saved → {path}")


# ── Main pipeline ────────────────────────────────────────────────────────────


def ingest(corpus_dir: Path | None = None) -> dict:
    """
    Run the full ingestion pipeline:
      1. Load files from corpus_dir
      2. Chunk text
      3. Compute embeddings
      4. Build FAISS index
      5. Save chunks + index to disk

    Returns a summary dict.
    """
    corpus_dir = corpus_dir or CORPUS_DIR
    print("=" * 60)
    print("  RAG Assistant — Ingestion Pipeline")
    print("=" * 60)

    # ── Step 1: Load files ───────────────────────────────────────────────
    print(f"\n1. Loading files from {corpus_dir}")
    supported = {".txt", ".md", ".markdown", ".rst", ".text", ".pdf"}
    files = sorted(
        f for f in corpus_dir.iterdir()
        if f.is_file() and f.suffix.lower() in supported
    )

    if not files:
        print(f"  ⚠ No supported files found in {corpus_dir}")
        print(f"  Supported extensions: {', '.join(sorted(supported))}")
        return {"status": "error", "message": "No files found"}

    print(f"  Found {len(files)} file(s)")

    # ── Step 2: Chunk ────────────────────────────────────────────────────
    print("\n2. Chunking documents")
    all_chunks: list[dict] = []
    seen_hashes: set[str] = set()

    for file_path in files:
        raw_text = load_file(file_path)
        if not raw_text:
            continue
        cleaned = clean_whitespace(raw_text)
        pieces = chunk_text(cleaned, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)

        for i, piece in enumerate(pieces):
            h = stable_hash(piece)
            if h in seen_hashes:
                continue
            seen_hashes.add(h)

            all_chunks.append({
                "chunk_id": len(all_chunks) + 1,
                "source": file_path.name,
                "text": piece,
                "hash": h,
            })
        print(f"  {file_path.name}: {len(pieces)} chunks")

    print(f"  Total unique chunks: {len(all_chunks)}")

    if not all_chunks:
        return {"status": "error", "message": "No chunks produced"}

    # ── Step 3: Embed ────────────────────────────────────────────────────
    print("\n3. Computing embeddings")
    start = time.time()
    texts = [c["text"] for c in all_chunks]
    embeddings = get_embeddings(texts)
    elapsed = round(time.time() - start, 2)
    print(f"  Embedded {len(texts)} chunks in {elapsed}s")
    print(f"  Embedding shape: {embeddings.shape}")

    # ── Step 4: Build index ──────────────────────────────────────────────
    print("\n4. Building FAISS index")
    index = build_faiss_index(embeddings)
    print(f"  Index size: {index.ntotal} vectors")

    # ── Step 5: Save ─────────────────────────────────────────────────────
    print("\n5. Saving to disk")
    save_index(index, INDEX_PATH)

    CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    CHUNKS_PATH.write_text(json.dumps(all_chunks, indent=2), encoding="utf-8")
    print(f"  Chunks saved → {CHUNKS_PATH}")

    summary = {
        "status": "ok",
        "files_processed": len(files),
        "total_chunks": len(all_chunks),
        "embedding_model": OPENAI_EMBEDDING_MODEL if USE_OPENAI else EMBEDDING_MODEL,
        "index_vectors": index.ntotal,
        "embedding_time_seconds": elapsed,
    }

    print("\n✓ Ingestion complete.")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    custom_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    ingest(custom_dir)
