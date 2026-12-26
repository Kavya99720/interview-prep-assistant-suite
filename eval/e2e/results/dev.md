# End-to-end evaluation: dev

Path: question -> agent -> MCP `search_notes` -> RAG index. No LLM was used (rule-based agent fallback).

- Run date: 2026-12-26
- Corpus: 6 fictional documents, 12 chunks; relevance threshold 0.05
- Questions: 8 (6 answerable, 2 not covered by the notes)

| Measure | Result |
|---|---|
| Agent called `search_notes` exactly once | 8/8 |
| Answerable: expected passage returned | 5/6 |
| Not covered: correctly answered "no matching notes" | 0/2 |

## Per question

| id | tool call | outcome | first chunk returned |
|---|---|---|---|
| e01 | ok | hit | array-patterns-1 |
| e02 | ok | hit | database-basics-1 |
| e03 | ok | hit | operating-systems-1 |
| e04 | ok | hit | networking-2 |
| e05 | ok | hit | behavioral-1 |
| e06 | ok | miss | behavioral-2 |
| e07 | ok | returned passages | behavioral-1 |
| e08 | ok | returned passages | resume-guide-1 |

## Limits

- Small sets: one question moves a rate by 5 to 10 points.
- Every question contains a cue such as "my notes", because that is what the fallback rule looks for; questions without a cue are not covered.
- The answer is the retrieved text, not a written answer; this does not measure answer quality.
- The weak relevance threshold lets unrelated questions through (see eval/rag results); expect misses on the not-covered questions.
