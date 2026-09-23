"""
Step: Retrieve the Most Relevant Chunks
Ranks chunks by cosine similarity to the query embedding and returns
the top-k, preserving original order on tied scores.
"""
import math


def retrieve_top_k(query_embedding, chunks, k):
    """
    Returns: ranked copies of the k most similar chunk records with scores
    """
    query_norm = math.sqrt(sum(v * v for v in query_embedding))

    scored = []
    for index, chunk in enumerate(chunks):
        embedding = chunk["embedding"]
        chunk_norm = math.sqrt(sum(v * v for v in embedding))

        if query_norm == 0 or chunk_norm == 0:
            score = 0.0
        else:
            dot = sum(q * c for q, c in zip(query_embedding, embedding))
            score = dot / (query_norm * chunk_norm)

        scored.append((index, score, chunk))

    # larger score first; original order preserved on ties (stable sort on index)
    scored.sort(key=lambda item: (-item[1], item[0]))

    results = []
    for index, score, chunk in scored[:k]:
        record = dict(chunk)
        record["score"] = score
        results.append(record)

    return results
