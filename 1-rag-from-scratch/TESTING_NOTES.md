# Testing & Debugging Notes

Real bugs found while testing this project end-to-end, and how they
were diagnosed and fixed. Map to regression tests in `tests/test_rag.py`.

## Bug 1: Citation ids breaking on periods in source filenames

**Symptom:** Ingesting a document with a realistic filename source
(e.g. `dsa-notes.txt`) and then asking an in-scope question about its
content returned "I don't know based on the provided context." even
though the answer was clearly retrievable.

**Root cause:** Chunk ids were built as `f"{source}-{i+1}"`, e.g.
`dsa-notes.txt-1`. The citation-validation regex only matches
characters `[A-Za-z0-9_-]` after the opening bracket, so on the string
`[dsa-notes.txt-1]` it stopped at the period and only captured
`dsa-notes`. That partial string never matched any id in the retrieved
set, so every citation was flagged as hallucinated and the pipeline
abstained — even for a fully grounded answer.

**How it was caught:** Manual end-to-end test through the FastAPI test
client using a realistic filename (not the sanitized short ids used in
the TensorTonic lab test cases) immediately reproduced the false
abstention. Printing the raw chunk id alongside the citation-validation
result showed the mismatch.

**Fix:** Sanitize the source name before building the id:
`re.sub(r"[^A-Za-z0-9_-]", "-", source)`.

**Regression test:** `TestPipelineIntegration::test_citation_id_with_dots_in_source_regression`

## Bug 2: Global in-memory store breaking test isolation

**Symptom:** Running the same test twice in a row, or running tests in
a different order, gave inconsistent results — a test asserting "no
documents ingested yet" would fail if it ran after a test that had
already ingested something.

**Root cause:** `pipeline.py` uses a single module-level `_STORE` dict
to hold ingested chunks (this mirrors a real constraint: no database
was set up for this scoped build). Every test that calls
`ingest_document()` permanently mutates shared state for the rest of
the test session.

**Fix:** Added a `reset_store()` function and a pytest `autouse`
fixture that resets the store before and after every test, so each
test starts from a clean slate regardless of execution order.

## Testing approach

- **Unit tests** for all 6 primitives, each checked against
  TensorTonic's own published test cases (not invented data) —
  chunking, embeddings (masked mean pooling), retrieval (cosine
  similarity), context building (word-budget cutoff), citation
  validation (accept/reject), and recall@k evaluation.
- **Integration tests** on the combined `ingest_document()` / `query()`
  pipeline: a real in-scope question returns a grounded, cited answer;
  a genuinely out-of-scope question correctly abstains instead of
  hallucinating.
- **Regression tests** for both bugs above.

## Run the tests

```bash
pip install -r requirements.txt pytest
pytest tests/ -v
```

## Found on code review (tests added, not tied to a user report)

- `overlap >= chunk_size` made the chunking loop never advance. Now rejected.
- Text made only of stop words crashed the vectorizer with a 500. Now a 400.
- `/api/rag/evaluate` crashed when nothing was ingested. Now a 409.
- Two sources whose names differ only in punctuation shared chunk ids. Now suffixed.
