"""
prompts.py — Prompt templates for the RAG chain.

The system prompt enforces grounded answers with citations.
"""

SYSTEM_PROMPT = """\
You are a precise research assistant. Answer the user's question using ONLY \
the context provided below. Follow these rules strictly:

1. Base your answer exclusively on the provided context chunks.
2. Cite your sources by referencing the chunk's source file in square brackets, \
   e.g. [source: filename.txt, chunk 3].
3. If the context does not contain enough information to answer, respond with: \
   "I don't have enough information in the provided documents to answer this question."
4. Do not invent, assume, or use outside knowledge.
5. Keep answers concise and factual.
"""

USER_PROMPT_TEMPLATE = """\
Context:
{context}

Question: {question}

Answer (cite sources):"""


def format_context(chunks: list[dict]) -> str:
    """Format retrieved chunks into a numbered context block."""
    parts = []
    for i, chunk in enumerate(chunks, 1):
        source = chunk.get("source", "unknown")
        chunk_id = chunk.get("chunk_id", i)
        text = chunk["text"]
        parts.append(
            f"[Chunk {chunk_id} | source: {source}]\n{text}"
        )
    return "\n\n---\n\n".join(parts)


def build_user_prompt(question: str, chunks: list[dict]) -> str:
    """Build the full user prompt with formatted context."""
    context = format_context(chunks)
    return USER_PROMPT_TEMPLATE.format(context=context, question=question)
