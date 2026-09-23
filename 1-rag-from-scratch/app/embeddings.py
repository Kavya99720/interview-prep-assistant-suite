"""
Step: Create Searchable Chunk Embeddings
Turns per-token vectors into one searchable vector per chunk via
masked mean pooling (ignoring padding tokens) + L2 normalization.
"""
import math


def embed_chunks(chunks, token_embeddings, attention_masks):
    """
    chunks: list of chunk dicts (id, text, source, ...)
    token_embeddings: list (per chunk) of list of token vectors
    attention_masks: list (per chunk) of list of 0/1 mask values

    Returns: new list of chunk dicts, each with an added "embedding" key.
    """
    results = []

    for chunk, tokens, mask in zip(chunks, token_embeddings, attention_masks):
        dim = len(tokens[0]) if tokens else 0
        summed = [0.0] * dim
        count = 0

        for token_vec, m in zip(tokens, mask):
            if m == 1:
                for d in range(dim):
                    summed[d] += token_vec[d]
                count += 1

        if count > 0:
            mean = [v / count for v in summed]
        else:
            mean = [0.0] * dim

        norm = math.sqrt(sum(v * v for v in mean))
        if norm > 0:
            embedding = [v / norm for v in mean]
        else:
            embedding = [0.0] * dim

        new_chunk = dict(chunk)  # copy, preserve every existing field
        new_chunk["embedding"] = embedding
        results.append(new_chunk)

    return results
