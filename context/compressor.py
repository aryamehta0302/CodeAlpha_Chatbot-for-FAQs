"""
Implement context compression.

Requirements:
- Reduce chunk size using extractive summarization
- Keep important sentences only
- Ensure final context fits within LLM limits
- Preserve meaning and citations
"""

def compress_context(chunks: list, max_words: int = 1000) -> str:
    """Compress context by extracting key sentences from chunks."""
    compressed_text = ""
    total_words = 0
    
    for chunk in chunks:
        sentences = chunk['text'].split('. ')
        for sentence in sentences:
            sentence_word_count = len(sentence.split())
            if total_words + sentence_word_count <= max_words:
                compressed_text += sentence + '. '
                total_words += sentence_word_count
            else:
                break
        if total_words >= max_words:
            break
    
    return compressed_text.strip()

