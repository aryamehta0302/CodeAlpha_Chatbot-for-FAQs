"""
Implement semantic query caching.

Requirements:
- Cache query embeddings + results
- Use Redis
- Support TTL (1h / 24h)
- Hash queries for lookup
- Reduce repeated computation
"""

import redis
class RedisCache:
    def __init__(self, host: str = 'localhost', port: int = 6379, db: int = 0):
        self.client = redis.Redis(host=host, port=port, db=db)
    
    def set(self, query: str, embedding: list, results: list, ttl: int = 3600):
        """Cache the query embedding and results with a TTL."""
        cache_key = self._hash_query(query)
        cache_value = {
            "embedding": embedding,
            "results": results
        }
        self.client.setex(cache_key, ttl, str(cache_value))
    
    def get(self, query: str):
        """Retrieve cached embedding and results for a query."""
        cache_key = self._hash_query(query)
        cached_data = self.client.get(cache_key)
        if cached_data:
            return eval(cached_data)  # Convert string back to dict
        return None
    
    def _hash_query(self, query: str) -> str:
        """Hash the query for consistent cache keys."""
        return f"cache:{hash(query)}"
    
# Example usage:
# cache = RedisCache()
# cache.set("What is the main topic?", [0.1, 0.2, 0.3], ["chunk1", "chunk2"], ttl=3600)
