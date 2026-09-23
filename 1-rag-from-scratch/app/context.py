"""
Step: Build Grounded Context
Assembles ranked chunks into labeled context text, stopping as soon as
the next chunk would exceed the word budget (never skips ahead).
"""


def build_grounded_context(retrieved_chunks, max_words):
    """
    Returns: formatted context string, "[id]\\ntext" blocks separated
    by a blank line, built from chunks that fit within max_words.
    """
    blocks = []
    word_count = 0

    for chunk in retrieved_chunks:
        text = chunk["text"]
        chunk_words = len(text.split())

        if word_count + chunk_words > max_words:
            break

        blocks.append(f"[{chunk['id']}]\n{text}")
        word_count += chunk_words

    return "\n\n".join(blocks)
