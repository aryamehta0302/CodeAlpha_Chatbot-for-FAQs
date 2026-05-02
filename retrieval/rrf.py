"""
Implement Reciprocal Rank Fusion (RRF).

Requirements:
- Combine BM25 and vector search results
- Use formula:
  score = sum(1 / (k + rank))
- Merge and rank final results
- Return top N results

This improves recall in hybrid retrieval systems.
"""

def reciprocal_rank_fusion(bm25_results: list, vector_results: list, k: int = 60, top_n: int = 5) -> list:
    """Combine BM25 and vector search results using RRF and return chunk payloads."""
    combined_scores = {}
    chunks_by_id = {}

    def _chunk_id(result: dict, fallback: str) -> str:
        metadata = result.get('metadata', {})
        return metadata.get('chunk_id', fallback)

    for rank, result in enumerate(bm25_results):
        chunk_id = _chunk_id(result, f"bm25_{rank}")
        chunks_by_id[chunk_id] = result
        combined_scores[chunk_id] = combined_scores.get(chunk_id, 0.0) + 1 / (k + rank + 1)

    for rank, result in enumerate(vector_results):
        chunk_id = _chunk_id(result, f"vec_{rank}")
        if chunk_id not in chunks_by_id:
            chunks_by_id[chunk_id] = result
        combined_scores[chunk_id] = combined_scores.get(chunk_id, 0.0) + 1 / (k + rank + 1)

    sorted_chunks = sorted(combined_scores.items(), key=lambda item: item[1], reverse=True)
    return [chunks_by_id[chunk_id] for chunk_id, _ in sorted_chunks[:top_n]]
# Example usage:
# bm25_results = [
#     {"metadata": {"chunk_id": "chunk1"}},
#     {"metadata": {"chunk_id": "chunk2"}},
#     {"metadata": {"chunk_id": "chunk3"}}
# ]
# vector_results = [
#     {"metadata": {"chunk_id": "chunk1"}},
#     {"metadata": {"chunk_id": "chunk2"}},
#     {"metadata": {"chunk_id": "chunk3"}}
# ]
# top_chunks = reciprocal_rank_fusion(bm25_results, vector_results, k=60, top_n=5)