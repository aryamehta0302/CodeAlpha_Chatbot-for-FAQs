"""
Implement Max Marginal Relevance (MMR).

Requirements:
- Remove redundant chunks
- Ensure diversity in retrieved context
- Balance relevance and novelty
"""

from torch import cosine_similarity


def mmr_rerank(chunks: list, query_embedding: list, chunk_embeddings: list, lambda_param: float = 0.5) -> list:
    """Rerank chunks using Max Marginal Relevance (MMR)."""
    selected_chunks = []
    remaining_chunks = list(range(len(chunks)))
    
    while remaining_chunks:
        mmr_scores = []
        for idx in remaining_chunks:
            relevance_score = cosine_similarity(query_embedding, chunk_embeddings[idx])
            redundancy_score = max([cosine_similarity(chunk_embeddings[idx], chunk_embeddings[selected_idx]) for selected_idx in selected_chunks]) if selected_chunks else 0
            mmr_score = lambda_param * relevance_score - (1 - lambda_param) * redundancy_score
            mmr_scores.append((idx, mmr_score))
        
        # Select chunk with highest MMR score
        best_idx, _ = max(mmr_scores, key=lambda x: x[1])
        selected_chunks.append(best_idx)
        remaining_chunks.remove(best_idx)
    
    return [chunks[idx] for idx in selected_chunks]