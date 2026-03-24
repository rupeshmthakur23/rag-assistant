"""
evaluation.py — Retrieval quality evaluation.

Measures Hit Rate@K and Mean Reciprocal Rank (MRR) against a labelled
test set. Metrics are computed from retrieved document source IDs,
NOT from generated answer text.

Usage:
    python -m backend.evaluation
"""

import json
import time
from pathlib import Path

from backend.config import EVAL_RESULTS_PATH, TOP_K
from backend.retriever import Retriever

TEST_SET_PATH = Path(__file__).parent / "test_set.json"


# ── Metrics ──────────────────────────────────────────────────────────────────


def hit_rate_at_k(
    retrieved_sources: list[str],
    expected_source: str,
    k: int = 3,
) -> int:
    """
    Did the expected source document appear in the top-K retrieved results?

    Evaluated on document source IDs (filenames), not on answer text.

    Returns:
        1 if hit, 0 if miss.
    """
    top_k = retrieved_sources[:k]
    return int(expected_source in top_k)


def mean_reciprocal_rank(
    retrieved_sources: list[str],
    expected_source: str,
) -> float:
    """
    At what rank does the expected source document first appear?

    Evaluated on document source IDs (filenames), not on answer text.

    Returns:
        1/rank if found, 0.0 if not found.
    """
    for rank, src in enumerate(retrieved_sources, 1):
        if src == expected_source:
            return 1.0 / rank
    return 0.0


# ── Test set ─────────────────────────────────────────────────────────────────


def load_test_set() -> list[dict]:
    """
    Load the evaluation test set.

    Each entry must have:
        question        — the query string
        expected_answer — the ground-truth answer (for documentation/review)
        expected_source — the filename that should appear in top-K results
    """
    if not TEST_SET_PATH.exists():
        raise FileNotFoundError(
            f"Test set not found at {TEST_SET_PATH}. "
            "Create it with question, expected_answer, and expected_source fields."
        )
    data = json.loads(TEST_SET_PATH.read_text(encoding="utf-8"))

    # Validate required fields
    for i, item in enumerate(data):
        for field in ("question", "expected_answer", "expected_source"):
            if field not in item:
                raise ValueError(
                    f"Test set item {i} is missing required field: {field}"
                )
    return data


# ── Runner ───────────────────────────────────────────────────────────────────


def run_evaluation(k: int | None = None) -> dict:
    """
    Evaluate retrieval quality on the full test set.

    Metrics are computed from retrieved document source IDs (filenames),
    not from generated answer text.

    Returns:
        {
            "hit_rate_at_k": float,
            "mrr": float,
            "k": int,
            "num_questions": int,
            "results": [...]
        }
    """
    k = k or TOP_K
    retriever = Retriever()
    test_set = load_test_set()

    print("=" * 60)
    print("  RAG Assistant — Retrieval Evaluation")
    print("=" * 60)
    print(f"  Test questions: {len(test_set)}")
    print(f"  K: {k}")
    print()

    hit_rates: list[int] = []
    mrr_scores: list[float] = []
    detailed_results: list[dict] = []

    for i, item in enumerate(test_set, 1):
        question = item["question"]
        expected_source = item["expected_source"]

        results = retriever.search(question, top_k=k)
        retrieved_sources = [r["source"] for r in results]

        hit = hit_rate_at_k(retrieved_sources, expected_source, k)
        mrr = mean_reciprocal_rank(retrieved_sources, expected_source)

        hit_rates.append(hit)
        mrr_scores.append(mrr)

        status = "✓" if hit else "✗"
        print(f"  {i:2d}. {status}  HR={hit}  MRR={mrr:.3f}  {question[:60]}")

        detailed_results.append({
            "question": question,
            "expected_source": expected_source,
            "retrieved_sources": retrieved_sources,
            "hit": hit,
            "mrr": round(mrr, 4),
        })

    avg_hit_rate = sum(hit_rates) / len(hit_rates) if hit_rates else 0
    avg_mrr = sum(mrr_scores) / len(mrr_scores) if mrr_scores else 0

    summary = {
        "hit_rate_at_k": round(avg_hit_rate, 4),
        "mrr": round(avg_mrr, 4),
        "k": k,
        "num_questions": len(test_set),
        "results": detailed_results,
    }

    print()
    print(f"  Hit Rate @{k}: {avg_hit_rate:.2%}")
    print(f"  MRR:           {avg_mrr:.3f}")
    print()

    _save_results_markdown(summary)
    return summary


def _save_results_markdown(summary: dict) -> None:
    """Write evaluation results to docs/evaluation_results.md."""
    k = summary["k"]
    lines = [
        "# Evaluation Results",
        "",
        f"> Generated on {time.strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Hit Rate @{k} | {summary['hit_rate_at_k']:.2%} |",
        f"| Mean Reciprocal Rank (MRR) | {summary['mrr']:.3f} |",
        f"| Test Questions | {summary['num_questions']} |",
        f"| Top-K | {k} |",
        "",
        "## What These Metrics Mean",
        "",
        f"**Hit Rate @{k}:** The fraction of questions where the expected source "
        f"document appeared in the top {k} retrieved chunks. Higher is better.",
        "",
        "**MRR (Mean Reciprocal Rank):** How high the expected document ranks on "
        "average. MRR of 1.0 means always #1. MRR of 0.5 means typically #2.",
        "",
        "## Methodology",
        "",
        "Metrics are computed from **retrieved document source IDs** (filenames), "
        "not from generated answer text. This isolates retrieval quality from "
        "generation quality — the retriever is the bottleneck in most RAG systems.",
        "",
        "## Per-Question Results",
        "",
        "| # | Question | Expected Source | Hit | MRR | Retrieved Sources |",
        "|---|---|---|---|---|---|",
    ]

    for i, r in enumerate(summary["results"], 1):
        q = r["question"][:45] + "…" if len(r["question"]) > 45 else r["question"]
        hit_icon = "✓" if r["hit"] else "✗"
        sources = ", ".join(r["retrieved_sources"][:3])
        lines.append(
            f"| {i} | {q} | {r['expected_source']} | {hit_icon} | {r['mrr']:.3f} | {sources} |"
        )

    lines.extend(["", "---", "", "*Generated by `python -m backend.evaluation`*"])

    EVAL_RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVAL_RESULTS_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"  Results saved → {EVAL_RESULTS_PATH}")


if __name__ == "__main__":
    run_evaluation()
