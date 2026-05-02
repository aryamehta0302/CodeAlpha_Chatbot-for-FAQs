"""
Implement cross-encoder reranking.

Requirements:
- Use sentence-transformers cross-encoder model
- Input: query + candidate chunks
- Output: relevance scores
- Return top 5 ranked chunks
- Optimize for CPU usage

This improves top-k accuracy significantly.
"""

from sentence_transformers import CrossEncoder


class CrossEncoderReranker:
    """Reusable cross-encoder reranker that avoids reloading model per query."""

    def __init__(self, model_name: str = 'cross-encoder/ms-marco-MiniLM-L-6-v2'):
        self.model = CrossEncoder(model_name)

    def rerank(self, query: str, candidate_chunks: list, top_k: int = 5) -> list:
        """Rerank candidate chunks based on relevance to the query."""
        if not candidate_chunks:
            return []

        inputs = [(query, chunk['text']) for chunk in candidate_chunks]
        scores = self.model.predict(inputs)
        scored_chunks = list(zip(candidate_chunks, scores))
        scored_chunks.sort(key=lambda x: x[1], reverse=True)
        return [chunk for chunk, _score in scored_chunks[:top_k]]


def rerank_chunks(query: str, candidate_chunks: list, model_name: str = 'cross-encoder/ms-marco-MiniLM-L-6-v2') -> list:
    """Backward-compatible helper for single-call reranking."""
    reranker = CrossEncoderReranker(model_name=model_name)
    return reranker.rerank(query=query, candidate_chunks=candidate_chunks, top_k=5)
# Example usage:
# query = "What is the main topic of the document?"
# candidate_chunks = [
#     {"text": "This document discusses machine learning techniques.", "metadata": {"chunk_id
#         "chunk1"}},
#     {"text": "This text is about cooking recipes.", "metadata": {"chunk_id