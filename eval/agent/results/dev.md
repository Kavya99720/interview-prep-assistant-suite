# Agent tool-selection evaluation: dev

No LLM was used. This measures the **rule-based fallback**, not the LLM agent.

- Run date: 2026-12-26
- Questions: 10 (fictional)

| Measure (strict trajectory match) | Passed |
|---|---|
| Tool and exact input | 10/10 |
| Tool only, input ignored | 10/10 |

## Per question

| id | tool and input | tool only | calls made |
|---|---|---|---|
| d01 | pass | pass | calculator(128 + 256) |
| d02 | pass | pass | calculator(45 * 18) |
| d03 | pass | pass | complexity_lookup(merge sort) |
| d04 | pass | pass | complexity_lookup(bubble sort) |
| d05 | pass | pass | calculate_cgpa(8,4;9,3;7,2) |
| d06 | pass | pass | calculate_cgpa(9,3;8,4) |
| d07 | pass | pass | check_eligibility(8.1,7.0) |
| d08 | pass | pass | check_eligibility(8.0,7.5) |
| d09 | pass | pass | check_resume_length(Built a library booking app with Flask and SQLite.) |
| d10 | pass | pass | none |

## Limits

- The set is still small; one question moves the pass rate a lot, so do not generalise.
- The dev questions were written by someone who had read the fallback rules, which were later changed to fix dev failures.
- The lookup tool is not covered.
- Gated calls are approved automatically.
