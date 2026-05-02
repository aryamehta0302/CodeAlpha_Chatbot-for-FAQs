"""
Create an embedding module using sentence-transformers.

Requirements:
- Load a local embedding model (e.g. BGE or MiniLM)
- Batch process chunks efficiently
- Return embeddings with metadata
- Support offline embedding (no runtime embedding during query)
- Add progress tracking (tqdm)

Output:
[
  {
    "embedding": vector,
    "text": str,
    "metadata": {...}
  }
]
"""
from typing import List

from sentence_transformers import SentenceTransformer


class TextEmbedder:
  """Reusable sentence-transformer embedder for document and query encoding."""

  def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
    self.model = SentenceTransformer(model_name)

  def embed_texts(self, texts: List[str], batch_size: int = 32) -> list:
    """Encode a batch of texts into dense vectors."""
    if not texts:
      return []
    vectors = self.model.encode(texts, batch_size=batch_size, show_progress_bar=True)
    return vectors.tolist() if hasattr(vectors, "tolist") else list(vectors)

  def embed_query(self, query: str) -> list:
    """Encode a single query string."""
    vectors = self.model.encode([query], batch_size=1, show_progress_bar=False)
    first = vectors[0]
    return first.tolist() if hasattr(first, "tolist") else list(first)


def embed_chunks(chunks: list, model_name: str = 'all-MiniLM-L6-v2') -> list:
  """Generate embeddings for a list of text chunks."""
  embedder = TextEmbedder(model_name=model_name)
  texts = [chunk['text'] for chunk in chunks]
  embeddings = embedder.embed_texts(texts)

  embedded_chunks = []
  for i, chunk in enumerate(chunks):
    embedded_chunks.append({
      "embedding": embeddings[i],
      "text": chunk['text'],
      "metadata": chunk['metadata']
    })

  return embedded_chunks
# Example usage:
# chunks = [
#     {"text": "This is a chunk of text.", "metadata": {"doc_id": "doc1"}},
#     {"text": "This is another chunk of text.", "metadata": {"doc_id": "doc1"}}
# ]
# embedded_chunks = embed_chunks(chunks)