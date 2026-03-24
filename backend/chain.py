"""
chain.py — RAG chain: retrieve context → generate answer.

Supports two backends:
  - Ollama (local, free, default)
  - OpenAI (if OPENAI_API_KEY is set)

The chain enforces grounded answers with citations via the prompt template.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

import requests

from backend.config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_TIMEOUT,
    OPENAI_API_KEY,
    OPENAI_CHAT_MODEL,
    USE_OPENAI,
)
from backend.prompts import SYSTEM_PROMPT, build_user_prompt
from backend.retriever import Retriever


@dataclass
class RAGResponse:
    """Structured response from the RAG chain."""

    answer: str
    sources: list[dict] = field(default_factory=list)
    model: str = ""
    error: str | None = None


class RAGChain:
    """Retrieval-augmented generation pipeline."""

    def __init__(self, retriever: Retriever | None = None) -> None:
        self.retriever = retriever or Retriever()

    # ── Generation backends ──────────────────────────────────────────────

    def _generate_ollama(self, system: str, user: str) -> str:
        """Call Ollama's local HTTP API."""
        url = f"{OLLAMA_BASE_URL}/api/chat"
        payload = {
            "model": OLLAMA_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
        }
        try:
            resp = requests.post(url, json=payload, timeout=OLLAMA_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            return data.get("message", {}).get("content", "").strip()
        except requests.ConnectionError:
            raise ConnectionError(
                f"Cannot connect to Ollama at {OLLAMA_BASE_URL}. "
                f"Start it with: ollama serve"
            )
        except requests.HTTPError as e:
            raise RuntimeError(f"Ollama returned an error: {e}")

    def _generate_openai(self, system: str, user: str) -> str:
        """Call OpenAI chat completions API."""
        import openai

        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.1,
            max_tokens=1024,
        )
        return response.choices[0].message.content.strip()

    def _generate(self, system: str, user: str) -> tuple[str, str]:
        """Route to the configured backend. Returns (answer, model_name)."""
        if USE_OPENAI:
            return self._generate_openai(system, user), OPENAI_CHAT_MODEL
        else:
            return self._generate_ollama(system, user), OLLAMA_MODEL

    # ── Main entry point ─────────────────────────────────────────────────

    def ask(self, question: str, top_k: int | None = None) -> RAGResponse:
        """
        Full RAG pipeline:
          1. Retrieve top-K chunks
          2. Build grounded prompt
          3. Generate answer with citations
        """
        try:
            # Retrieve
            chunks = self.retriever.search(question, top_k=top_k)
            if not chunks:
                return RAGResponse(
                    answer="I don't have enough information in the provided "
                    "documents to answer this question.",
                    sources=[],
                    model="n/a",
                )

            # Build prompt
            user_prompt = build_user_prompt(question, chunks)

            # Generate
            answer, model = self._generate(SYSTEM_PROMPT, user_prompt)

            # Package sources (without the full text, for the API response)
            sources = [
                {
                    "chunk_id": c["chunk_id"],
                    "source": c["source"],
                    "score": c["score"],
                    "text_preview": c["text"][:200] + "…"
                    if len(c["text"]) > 200
                    else c["text"],
                }
                for c in chunks
            ]

            return RAGResponse(answer=answer, sources=sources, model=model)

        except Exception as e:
            return RAGResponse(
                answer="An error occurred while generating the answer.",
                error=str(e),
            )
