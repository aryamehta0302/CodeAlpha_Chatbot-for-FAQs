"""Evaluation helpers for response quality and latency metrics."""

from statistics import mean
from typing import Dict, List


def summarize_latency_runs(runs: List[Dict]) -> Dict:
    """Summarize latency metrics across multiple runs."""
    if not runs:
        return {
            "count": 0,
            "retrieval_time_ms_avg": 0.0,
            "rerank_time_ms_avg": 0.0,
            "llm_response_time_ms_avg": 0.0,
            "total_latency_ms_avg": 0.0,
        }

    retrieval = [run.get("retrieval_time_ms", 0.0) for run in runs]
    rerank = [run.get("rerank_time_ms", 0.0) for run in runs]
    llm = [run.get("llm_response_time_ms", 0.0) for run in runs]
    total = [run.get("total_latency_ms", 0.0) for run in runs]

    return {
        "count": len(runs),
        "retrieval_time_ms_avg": round(mean(retrieval), 3),
        "rerank_time_ms_avg": round(mean(rerank), 3),
        "llm_response_time_ms_avg": round(mean(llm), 3),
        "total_latency_ms_avg": round(mean(total), 3),
    }


def summarize_answer_quality(rows: List[Dict]) -> Dict:
    """Return average faithfulness and answer relevance from precomputed RAGAS rows."""
    if not rows:
        return {
            "count": 0,
            "faithfulness_avg": 0.0,
            "answer_relevance_avg": 0.0,
        }

    faithfulness = [row.get("faithfulness", 0.0) for row in rows]
    relevance = [row.get("answer_relevance", 0.0) for row in rows]

    return {
        "count": len(rows),
        "faithfulness_avg": round(mean(faithfulness), 4),
        "answer_relevance_avg": round(mean(relevance), 4),
    }
