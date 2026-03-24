"""
api.py — FastAPI backend for the RAG assistant.

Endpoints:
    GET  /health       — readiness check
    POST /ingest       — trigger document ingestion
    POST /ask          — ask a question (retrieve + generate)
    GET  /evaluation   — run retrieval evaluation

Usage:
    uvicorn backend.api:app --reload --port 8000
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.chain import RAGChain
from backend.config import API_HOST, API_PORT, CORPUS_DIR, USE_OPENAI
from backend.evaluation import run_evaluation
from backend.ingest import ingest
from backend.retriever import Retriever

# ── App setup ────────────────────────────────────────────────────────────────

app = FastAPI(
    title="RAG Assistant",
    description="Retrieval-Augmented Generation with evaluation metrics",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared instances (lazy-loaded)
_retriever = Retriever()
_chain = RAGChain(retriever=_retriever)


# ── Request / Response models ────────────────────────────────────────────────


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    top_k: int | None = Field(None, ge=1, le=20)


class AskResponse(BaseModel):
    answer: str
    sources: list[dict]
    model: str
    error: str | None = None


class IngestRequest(BaseModel):
    corpus_dir: str | None = None


class IngestResponse(BaseModel):
    status: str
    files_processed: int = 0
    total_chunks: int = 0
    embedding_model: str = ""
    index_vectors: int = 0
    embedding_time_seconds: float = 0.0
    message: str = ""


class HealthResponse(BaseModel):
    status: str
    index_ready: bool
    num_chunks: int
    backend: str


# ── Endpoints ────────────────────────────────────────────────────────────────


@app.get("/health", response_model=HealthResponse)
def health():
    """Check if the system is ready to serve queries."""
    ready = _retriever.is_ready
    return HealthResponse(
        status="ok" if ready else "no_index",
        index_ready=ready,
        num_chunks=_retriever.num_chunks if ready else 0,
        backend="openai" if USE_OPENAI else "ollama",
    )


@app.post("/ingest", response_model=IngestResponse)
def ingest_endpoint(req: IngestRequest | None = None):
    """Trigger document ingestion from the corpus directory."""
    try:
        corpus = Path(req.corpus_dir) if req and req.corpus_dir else CORPUS_DIR
        if not corpus.exists():
            raise HTTPException(
                status_code=400,
                detail=f"Corpus directory not found: {corpus}",
            )
        result = ingest(corpus)

        # Reload the retriever so it picks up the new index
        _retriever._index = None
        _retriever._chunks = []

        return IngestResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ask", response_model=AskResponse)
def ask_endpoint(req: AskRequest):
    """Ask a question — retrieves context and generates a grounded answer."""
    if not _retriever.is_ready:
        raise HTTPException(
            status_code=400,
            detail="Index not ready. Call POST /ingest first.",
        )
    response = _chain.ask(req.question, top_k=req.top_k)
    return AskResponse(
        answer=response.answer,
        sources=response.sources,
        model=response.model,
        error=response.error,
    )


@app.get("/evaluation")
def evaluation_endpoint():
    """Run the retrieval evaluation suite and return metrics."""
    if not _retriever.is_ready:
        raise HTTPException(
            status_code=400,
            detail="Index not ready. Call POST /ingest first.",
        )
    try:
        results = run_evaluation()
        return results
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Run directly ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=API_HOST, port=API_PORT)
