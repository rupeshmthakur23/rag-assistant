# RAG Assistant — Local-First Retrieval-Augmented Generation

A local-first Retrieval-Augmented Generation (RAG) system built with FastAPI, FAISS, sentence-transformers, Ollama, and React.

It ingests documents, builds a vector index, retrieves relevant context, and generates grounded answers with citations. The project also includes a retrieval evaluation suite using Hit Rate@3 and Mean Reciprocal Rank (MRR).

---

## Evaluation Results

| Metric | Score |
|---|---:|
| Hit Rate @3 | 100.00% |
| MRR | 1.000 |
| Test Questions | 20 |

Full breakdown: [`docs/evaluation_results.md`](docs/evaluation_results.md)

---

## Demo

![RAG Assistant UI](docs/ui.png)

---

## Why this project

Most RAG projects stop at “it answers questions.” This project focuses on building a **complete, testable system**:

- End-to-end pipeline (ingestion → retrieval → generation)
- Source-grounded answers (no blind generation)
- Persistent FAISS index (no recomputation)
- Built-in evaluation metrics (not just demo outputs)
- Clean API + frontend interface

This makes the system easier to reason about, debug, and explain in interviews.

---

## Features

- Document ingestion (`.txt`, `.md`, optional `.pdf`)
- Chunking with overlap for better context retention
- Local embeddings using `sentence-transformers`
- FAISS vector search (fast and deterministic)
- Local LLM inference via Ollama (`llama3`)
- Grounded answers with source citations
- FastAPI backend with REST endpoints
- React + Vite frontend chat UI
- Retrieval evaluation with Hit Rate@3 and MRR
- Optional OpenAI fallback via environment variable

---

## Architecture

```text
Documents
   ↓
Chunking
   ↓
Embeddings
   ↓
FAISS Index
   ↓
Top-K Retrieval
   ↓
Prompt Assembly
   ↓
LLM Generation
   ↓
Answer + Sources