def recall_at_k(retrieved_ids, expected_ids, k):
    """
    Returns: Recall@k as a float between 0.0 and 1.0
    """
    top_k = set(retrieved_ids[:k])
    expected = set(expected_ids)

    found = len(top_k & expected)
    return found / len(expected)
