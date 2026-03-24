"""
retriever.py — FAISS-based retrieval engine.

Loads the persisted index and chunk metadata, embeds the query, and returns
the top-K most similar chunks.
"""

from __future__ import annotations

import json

import numpy as np

from backend.config import (
    CHUNKS_PATH,
    EMBEDDING_MODEL,
    INDEX_PATH,
    OPENAI_API_KEY,
    OPENAI_EMBEDDING_MODEL,
    TOP_K,
    USE_OPENAI,
)


class Retriever:
    """Stateful retriever: loads index once, serves many queries."""

    def __init__(self) -> None:
        self._index = None
        self._chunks: list[dict] = []
        self._embed_model = None

    # ── Lazy loading ─────────────────────────────────────────────────────

    def _load_index(self) -> None:
        import faiss

        if not INDEX_PATH.exists():
            raise FileNotFoundError(
                f"FAISS index not found at {INDEX_PATH}. "
                "Run `python -m backend.ingest` first."
            )
        self._index = faiss.read_index(str(INDEX_PATH))

    def _load_chunks(self) -> None:
        if not CHUNKS_PATH.exists():
            raise FileNotFoundError(
                f"Chunks file not found at {CHUNKS_PATH}. "
                "Run `python -m backend.ingest` first."
            )
        self._chunks = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))

    def _load_local_model(self) -> None:
        if self._embed_model is None and not USE_OPENAI:
            from sentence_transformers import SentenceTransformer

            self._embed_model = SentenceTransformer(EMBEDDING_MODEL)

    def _ensure_loaded(self) -> None:
        if self._index is None:
            self._load_index()
        if not self._chunks:
            self._load_chunks()
        self._load_local_model()

    # ── Embedding ────────────────────────────────────────────────────────

    def _embed_query(self, query: str) -> np.ndarray:
        """Embed a single query string."""
        if USE_OPENAI:
            import openai

            client = openai.OpenAI(api_key=OPENAI_API_KEY)
            response = client.embeddings.create(
                model=OPENAI_EMBEDDING_MODEL,
                input=[query],
            )
            vec = response.data[0].embedding
            return np.array([vec], dtype=np.float32)
        else:
            vec = self._embed_model.encode([query])
            return np.array(vec, dtype=np.float32)

    # ── Search ───────────────────────────────────────────────────────────

    def search(self, query: str, top_k: int | None = None) -> list[dict]:
        """
        Return the top-K chunks most similar to the query.

        Each returned dict contains:
          chunk_id, source, text, score (L2 distance — lower = better)
        """
        self._ensure_loaded()
        k = top_k or TOP_K

        query_vec = self._embed_query(query)
        distances, indices = self._index.search(query_vec, k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0 or idx >= len(self._chunks):
                continue
            chunk = self._chunks[idx].copy()
            chunk["score"] = round(float(dist), 4)
            results.append(chunk)

        return results

    # ── Stats ────────────────────────────────────────────────────────────

    @property
    def is_ready(self) -> bool:
        try:
            self._ensure_loaded()
            return self._index is not None and len(self._chunks) > 0
        except FileNotFoundError:
            return False

    @property
    def num_chunks(self) -> int:
        self._ensure_loaded()
        return len(self._chunks)
