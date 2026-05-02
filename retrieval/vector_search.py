"""
Implement vector search using Qdrant.

Requirements:
- Create collection if not exists
- Insert embeddings with metadata
- Perform similarity search (top-k)
- Support filtering by metadata (doc_type, date, etc.)
- Optimize for large-scale usage

Return top-k relevant chunks.
"""

from typing import Dict, List

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, FieldCondition, Filter, MatchValue, PointStruct, VectorParams


class VectorSearch:
    def __init__(self, collection_name: str, host: str = 'localhost', port: int = 6333):
        self.collection_name = collection_name
        self._qdrant_available = False
        self._in_memory_points: List[dict] = []
        self._chunks_by_id: Dict[str, dict] = {}

        try:
            self.client = QdrantClient(host=host, port=port)
            self.client.get_collections()
            self._qdrant_available = True
        except Exception:
            self.client = None

    def _ensure_collection(self, vector_size: int):
        """Create collection if it does not exist."""
        if not self._qdrant_available:
            return
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )

    def insert_embeddings(self, embeddings: list):
        """Insert embeddings with metadata into vector store (Qdrant or in-memory)."""
        if not embeddings:
            return

        vector_size = len(embeddings[0]['embedding'])
        self._ensure_collection(vector_size=vector_size)

        points = []
        for item in embeddings:
            metadata = dict(item['metadata'])
            chunk_id = str(metadata.get('chunk_id'))
            chunk_payload = {
                "text": item['text'],
                "metadata": metadata,
            }
            self._chunks_by_id[chunk_id] = chunk_payload

            point = {
                "id": chunk_id,
                "vector": item['embedding'],
                "payload": {
                    "text": item['text'],
                    "metadata": metadata,
                },
            }
            points.append(point)

        if self._qdrant_available:
            qdrant_points = [PointStruct(**point) for point in points]
            self.client.upsert(collection_name=self.collection_name, points=qdrant_points)
        else:
            self._in_memory_points = points

    def _passes_filters(self, metadata: dict, filters: dict) -> bool:
        if not filters:
            return True
        for key, value in filters.items():
            if metadata.get(key) != value:
                return False
        return True

    def _search_in_memory(self, query_embedding: list, top_k: int = 5, filters: dict = None) -> list:
        q = np.array(query_embedding, dtype=float)
        q_norm = np.linalg.norm(q) + 1e-12

        scored = []
        for point in self._in_memory_points:
            metadata = point["payload"]["metadata"]
            if not self._passes_filters(metadata, filters):
                continue
            vec = np.array(point["vector"], dtype=float)
            score = float(np.dot(q, vec) / (q_norm * (np.linalg.norm(vec) + 1e-12)))
            scored.append((score, point))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "text": point["payload"]["text"],
                "metadata": point["payload"]["metadata"],
                "score": score,
            }
            for score, point in scored[:top_k]
        ]

    def search(self, query_embedding: list, top_k: int = 5, filters: dict = None) -> list:
        """Perform similarity search and return top-k relevant chunks."""
        if self._qdrant_available:
            query_filter = None
            if filters:
                query_filter = Filter(
                    must=[
                        FieldCondition(key=f"metadata.{key}", match=MatchValue(value=value))
                        for key, value in filters.items()
                    ]
                )

            points = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                query_filter=query_filter,
                limit=top_k,
                with_payload=True,
            )
            return [
                {
                    "text": point.payload.get("text", ""),
                    "metadata": point.payload.get("metadata", {}),
                    "score": point.score,
                }
                for point in points
            ]

        return self._search_in_memory(query_embedding=query_embedding, top_k=top_k, filters=filters)
# Example usage:
# vector_search = VectorSearch(collection_name="my_collection")
# vector_search.insert_embeddings(embedded_chunks)
# query_embedding = model.encode("What is the main topic of the document?")