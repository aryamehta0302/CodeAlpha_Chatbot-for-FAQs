"""
Build hybrid retrieval pipeline.

Steps:
1. Apply metadata filter
2. Run BM25 retrieval
3. Run vector search
4. Fuse results using RRF

Return top 20 candidate chunks.
"""

from typing import Callable

from .bm25 import BM25Retriever
from .rrf import reciprocal_rank_fusion
from .vector_search import VectorSearch


class HybridRetriever:
    def __init__(self, chunks: list, collection_name: str, embed_query_fn: Callable[[str], list]):
        self.bm25_retriever = BM25Retriever(chunks)
        self.vector_search = VectorSearch(collection_name=collection_name)
        self.embed_query_fn = embed_query_fn

    def retrieve(self, query: str, top_k: int = 20, filters: dict = None) -> list:
        """Retrieve relevant chunks using BM25 + vector search + RRF."""
        bm25_results = self.bm25_retriever.search(query, top_k=top_k)
        query_embedding = self.embed_query_fn(query)
        vector_results = self.vector_search.search(query_embedding, top_k=top_k, filters=filters)
        return reciprocal_rank_fusion(bm25_results, vector_results, k=60, top_n=top_k)
# Example usage:
# chunks = [...]  # List of chunk dicts with 'text' and 'metadata'
# hybrid_retriever = HybridRetriever(chunks, collection_name="my_collection")
# results = hybrid_retriever.retrieve("What is the main topic of the document?", top
# -k=20, filters={"doc_type": "report"})
