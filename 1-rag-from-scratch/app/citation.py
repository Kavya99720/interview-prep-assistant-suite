"""
Step: Validate Citations Against Retrieved Evidence
Reads bracketed ids from a generated answer and validates each one
against the retrieved source ids. Rejects with a standard abstention
object if the answer is empty, uncited, or cites an unknown id.
"""
import re

CITATION_PATTERN = re.compile(r"\[([A-Za-z0-9][A-Za-z0-9_-]*)\]")

ABSTENTION = {"answer": "I don't know based on the provided context.", "citations": []}


def validate_citations(answer, retrieved_ids):
    """
    Returns: {"answer": str, "citations": list[str]}
    """
    trimmed = answer.strip()

    if not trimmed:
        return dict(ABSTENTION)

    retrieved_set = set(retrieved_ids)  # do not mutate retrieved_ids

    seen = []
    for match in CITATION_PATTERN.finditer(trimmed):
        cid = match.group(1)
        if cid not in seen:
            seen.append(cid)

    if not seen:
        return dict(ABSTENTION)

    if any(cid not in retrieved_set for cid in seen):
        return dict(ABSTENTION)

    return {"answer": trimmed, "citations": seen}
