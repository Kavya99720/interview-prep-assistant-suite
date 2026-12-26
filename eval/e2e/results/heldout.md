# End-to-end evaluation: heldout

Path: question -> agent -> MCP `search_notes` -> RAG index. No LLM was used (rule-based agent fallback).

- Run date: 2026-12-26
- Corpus: 6 fictional documents, 12 chunks; relevance threshold 0.05
- Questions: 12 (10 answerable, 2 not covered by the notes)
- The heldout questions were written by the assistant in the chat, after it had seen the dev results and knew how the agent's fallback routes questions. It only checked that each question reaches the notes tool, never what the tool returned for them. The set is therefore not fully blind.

| Measure | Result |
|---|---|
| Agent called `search_notes` exactly once | 12/12 |
| Answerable: expected passage returned | 10/10 |
| Not covered: correctly answered "no matching notes" | 0/2 |

## Per question

| id | tool call | outcome | first chunk returned |
|---|---|---|---|
| e09 | ok | hit | operating-systems-2 |
| e10 | ok | hit | array-patterns-1 |
| e11 | ok | hit | database-basics-2 |
| e12 | ok | hit | database-basics-1 |
| e13 | ok | hit | operating-systems-1 |
| e14 | ok | hit | operating-systems-1 |
| e15 | ok | hit | networking-2 |
| e16 | ok | hit | networking-1 |
| e17 | ok | hit | behavioral-1 |
| e18 | ok | hit | resume-guide-1 |
| e19 | ok | returned passages | behavioral-1 |
| e20 | ok | returned passages | array-patterns-2 |

## Limits

- Small sets: one question moves a rate by 5 to 10 points.
- Every question contains a cue such as "my notes", because that is what the fallback rule looks for; questions without a cue are not covered.
- The answer is the retrieved text, not a written answer; this does not measure answer quality.
- The weak relevance threshold lets unrelated questions through (see eval/rag results); expect misses on the not-covered questions.
