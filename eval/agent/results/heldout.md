# Agent tool-selection evaluation: heldout

No LLM was used. This measures the **rule-based fallback**, not the LLM agent.

- Run date: 2026-12-26
- Questions: 10 (fictional)
- The original heldout set was discarded because its author had also written the fallback rules. The replacement set of 10 questions was written by the assistant in the chat, which had read the original fallback code and a short description of the revised rules (not the revised code), and did not run the questions before they were fixed. The set is therefore not fully blind.

| Measure (strict trajectory match) | Passed |
|---|---|
| Tool and exact input | 9/10 |
| Tool only, input ignored | 9/10 |

## Per question

| id | tool and input | tool only | calls made |
|---|---|---|---|
| h01 | pass | pass | calculator(15 * 12 + 30) |
| h02 | pass | pass | calculator(1000 / 8) |
| h03 | pass | pass | complexity_lookup(quick sort) |
| h04 | pass | pass | complexity_lookup(hash table search) |
| h05 | pass | pass | calculate_cgpa(10,4;8,3;9,3) |
| h06 | pass | pass | calculate_cgpa(9,4;7,3) |
| h07 | pass | pass | check_eligibility(6.8,7.0) |
| h08 | fail | fail | none |
| h09 | pass | pass | check_resume_length(Python developer with two internships and three projects.) |
| h10 | pass | pass | none |

## Limits

- The set is still small; one question moves the pass rate a lot, so do not generalise.
- The lookup tool is not covered.
- Gated calls are approved automatically.
