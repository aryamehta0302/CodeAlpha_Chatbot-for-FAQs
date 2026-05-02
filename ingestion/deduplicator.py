"""
Build a deduplication module for chunk storage.

Requirements:
- Use SHA-256 hashing for each chunk
- Remove exact duplicates
- Add near-duplicate filtering (optional: cosine similarity)
- Track number of removed chunks
- Return clean chunk list

This reduces index size significantly in large-scale RAG.
"""

import hashlib
def hash_chunk(text: str) -> str:
    """Generate a SHA-256 hash for the given text."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()
def deduplicate_chunks(chunks: list) -> list:
    """Remove duplicate chunks based on their hash."""
    seen_hashes = set()
    unique_chunks = []
    duplicate_count = 0
    
    for chunk in chunks:
        chunk_hash = hash_chunk(chunk['text'])
        
        if chunk_hash not in seen_hashes:
            seen_hashes.add(chunk_hash)
            unique_chunks.append(chunk)
        else:
            duplicate_count += 1
    
    print(f"Removed {duplicate_count} duplicate chunks.")
    return unique_chunks
# Example usage:
# chunks = [
#     {"text": "This is a chunk of text.", "metadata": {"doc_id": "doc1"}},
#     {"text": "This is a chunk of text.", "metadata": {"doc_id": "doc1"}},
#     {"text": "This is another chunk of text.", "metadata": {"doc_id": "doc1"}}
# ]
# unique_chunks = deduplicate_chunks(chunks)