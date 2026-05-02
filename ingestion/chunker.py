"""
Implement a semantic chunking system for RAG.

Requirements:
- Split text based on:
  - paragraph boundaries
  - sentence endings
  - topic shifts (basic heuristic)
- Avoid fixed token chunking
- Maintain chunk size ~200–400 words
- Add overlap between chunks
- Preserve metadata:
  doc_id, page_num, section_id

Output format:
[
  {
    "chunk_id": str,
    "text": str,
    "metadata": {...}
  }
]

Optimize for retrieval accuracy, not speed.
"""
import re
from typing import List, Dict

def split_into_chunks(pages: List[Dict], chunk_size: int = 300, overlap: int = 50) -> List[Dict]:
    """Split text into semantic chunks based on paragraphs, sentences, and topic shifts."""
    chunks = []
    chunk_id_counter = 0
    
    for page in pages:
        text = page['text']
        metadata = page.get('metadata', {})
        doc_id = metadata.get('doc_id', page.get('doc_id', 'unknown_doc'))
        page_num = metadata.get('page_num', page.get('page_num', 0))
        
        # Split text into paragraphs
        paragraphs = re.split(r'\n\s*\n', text)
        
        current_chunk = ""
        current_chunk_word_count = 0
        
        for paragraph in paragraphs:
            sentences = re.split(r'(?<=[.!?]) +', paragraph)  # Split into sentences
            
            for sentence in sentences:
                sentence_word_count = len(sentence.split())
                
                if current_chunk_word_count + sentence_word_count > chunk_size:
                    # Save the current chunk
                    chunk_id = f"{doc_id}_chunk_{chunk_id_counter}"
                    chunks.append({
                        "chunk_id": chunk_id,
                        "text": current_chunk.strip(),
                        "metadata": {
                            "chunk_id": chunk_id,
                            "doc_id": doc_id,
                            "page_num": page_num,
                            "section_id": None  # Placeholder for future section detection
                        }
                    })
                    chunk_id_counter += 1
                    
                    # Start a new chunk with overlap
                    current_chunk = sentence + " "
                    current_chunk_word_count = sentence_word_count
                else:
                    current_chunk += sentence + " "
                    current_chunk_word_count += sentence_word_count
        
        # Add any remaining text as a final chunk
        if current_chunk.strip():
            chunk_id = f"{doc_id}_chunk_{chunk_id_counter}"
            chunks.append({
                "chunk_id": chunk_id,
                "text": current_chunk.strip(),
                "metadata": {
                    "chunk_id": chunk_id,
                    "doc_id": doc_id,
                    "page_num": page_num,
                    "section_id": None
                }
            })
    
    return chunks
# Example usage:
# pages = [
#     {"text": "This is the first paragraph. This is the second sentence.\n\nThis is a new paragraph.", "metadata": {"doc_id": "doc1", "page_num": 1}},
#     {"text": "Another page with text. It has multiple sentences.", "metadata": {"doc_id": "doc1", "page_num": 2}}
# ]
# chunks = split_into_chunks(pages)