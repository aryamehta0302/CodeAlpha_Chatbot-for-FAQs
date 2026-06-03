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

    if not chunks:
        return ""

    for chunk in chunks:
        # support chunk as dict with 'text' or plain string
        if isinstance(chunk, dict):
            text = chunk.get("text") or ""
        else:
            text = str(chunk or "")

        if not text:
            continue

        sentences = text.split('. ')
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            sentence_word_count = len(sentence.split())
            if total_words + sentence_word_count <= max_words:
                compressed_text += sentence + '. '
                total_words += sentence_word_count
            else:
                break
        if total_words >= max_words:
            break

    return compressed_text.strip() or ""


