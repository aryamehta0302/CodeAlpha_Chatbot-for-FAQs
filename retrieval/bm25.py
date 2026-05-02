"""
Implement BM25 keyword-based retrieval.

Requirements:
- Use rank-bm25
- Index chunk texts
- Return top-k results for query
- Maintain mapping to metadata

This will be combined with vector search.
"""

from rank_bm25 import BM25Okapi
class BM25Retriever:
    def __init__(self, chunks: list):
        """Initialize BM25 retriever with chunk texts."""
        self.chunks = chunks
        self.texts = [chunk['text'] for chunk in chunks]
        self.tokenized_texts = [text.split() for text in self.texts]
        self.bm25 = BM25Okapi(self.tokenized_texts)
    
    def search(self, query: str, top_k: int = 5) -> list:
        """Search for relevant chunks based on the query."""
        tokenized_query = query.split()
        scores = self.bm25.get_scores(tokenized_query)
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        
        return [self.chunks[i] for i in top_indices]
# Example usage:
# chunks = [
#     {"text": "This is a chunk of text about machine learning.", "metadata":
#         {"doc_id": "doc1", "page_num": 1}},
#     {"text": "This chunk discusses deep learning techniques.", "metadata":
#         {"doc_id": "doc1", "page_num": 2}},
#     {"text": "This is unrelated text about cooking recipes.", "metadata":
#         {"doc_id": "doc1", "page_num": 3}}
# ]
# bm25_retriever = BM25Retriever(chunks)
# results = bm25_retriever.search("machine learning", top_k=2)