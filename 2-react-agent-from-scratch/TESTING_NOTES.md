# Testing & Debugging Notes

Real bugs found while testing this project end-to-end, and how they
were diagnosed and fixed. These map to specific regression tests in
`tests/test_agent.py`.

## Bug 1: Eligibility check failing on natural-language questions

**Symptom:** Asking "Am I eligible with cgpa 8.32, min required 7.5?"
returned `not_eligible` even though 8.32 ≥ 7.5.

**Root cause:** The eligibility intent handler used a regex expecting
two numbers directly separated by a comma (`[\d.]+\s*,\s*[\d.]+`). In
the real question, the numbers are separated by the words "min
required", not just a comma — so the regex never matched, and the code
silently fell back to a default `"0,0"` input, which produces a
misleadingly confident (but wrong) `not_eligible` result.

**How it was caught:** Ran the endpoint manually with a realistic
sentence instead of only the clean unit-test format, and inspected the
`trajectory` field in the response — it showed `action_input: "0,0"`
instead of the real numbers, which immediately revealed the extraction
was silently failing rather than the eligibility logic itself.

**Fix:** Replaced the single-regex approach with `re.findall(r"\d+\.?\d*", question)`
to pull out *all* numbers in the sentence regardless of the words
between them, then take the first two in order.

**Regression test:** `TestAgentLoop::test_eligibility_natural_language_regression`
— asserts both the final answer AND the exact `action_input` the agent
used, so a future regression (falling back to a default) would be
caught even if it coincidentally produced the right answer.

## Bug 2 (companion project, RAG): citation ids breaking on periods

Found in the RAG project — chunk ids were built as `f"{source}-{i+1}"`
where `source` was a filename like `dsa-notes.txt`. The citation
validation regex only allows letters/digits/underscore/hyphen, so a
period in the id caused partial-match failures and the pipeline
incorrectly abstained ("I don't know") even for in-scope questions.
Fixed by sanitizing the source name before using it in an id:
`re.sub(r"[^A-Za-z0-9_-]", "-", source)`.

## Testing approach

- **Unit tests** for every individual tool (`calculator`, `lookup`,
  `calculate_cgpa`, `check_eligibility`, `check_resume_length`,
  `complexity_lookup`) covering both valid and malformed input.
- **Integration tests** on `run_agent()` — the full Thought → Action →
  Observation loop — checking the final answer, the status, and that
  the trajectory is actually recorded.
- **Regression tests** for the two bugs above, so they can't silently
  reappear.
- Manual testing via FastAPI's `/docs` Swagger UI with realistic,
  messy natural-language questions (not just clean unit-test inputs)
  is what actually surfaced Bug 1 — automated tests alone would not
  have caught it, since the unit test for `check_eligibility()` itself
  used clean comma-separated input and passed.

## Run the tests

```bash
pip install -r requirements.txt pytest
pytest tests/ -v
```
