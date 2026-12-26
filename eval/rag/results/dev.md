# RAG retrieval evaluation: dev

No LLM was used. This measures TF-IDF retrieval and the relevance threshold only.

- Run date: 2026-12-26
- Corpus: 6 fictional documents, 12 chunks
- Questions: 15 (12 answerable, 3 unanswerable)
- Relevance threshold: 0.05

## Ranking (answerable questions, before the threshold)

| Metric | TF-IDF | Random ranking (expected) |
|---|---|---|
| hit@1 | 0.833 | 0.090 |
| hit@3 | 1.000 | 0.267 |
| MRR | 0.917 | 0.269 |

## Threshold

- Unanswerable questions rejected: 1/3
- Answerable questions wrongly rejected: 0/12

| Threshold | Unanswerable rejected | Answerable wrongly rejected |
|---|---|---|
| 0.0 | 0/3 | 0/12 |
| 0.02 | 1/3 | 0/12 |
| 0.05 | 1/3 | 0/12 |
| 0.08 | 1/3 | 0/12 |
| 0.1 | 1/3 | 1/12 |
| 0.15 | 2/3 | 3/12 |
| 0.2 | 3/3 | 4/12 |
| 0.25 | 3/3 | 6/12 |
| 0.3 | 3/3 | 8/12 |

## Per question

| id | answerable | rank of first relevant chunk | top score |
|---|---|---|---|
| d01 | yes | 1 | 0.299 |
| d02 | yes | 1 | 0.406 |
| d03 | yes | 1 | 0.337 |
| d04 | yes | 1 | 0.256 |
| d05 | yes | 1 | 0.161 |
| d06 | yes | 1 | 0.145 |
| d07 | yes | 1 | 0.223 |
| d08 | yes | 2 | 0.088 |
| d09 | yes | 1 | 0.211 |
| d10 | yes | 2 | 0.123 |
| d11 | yes | 1 | 0.304 |
| d12 | yes | 1 | 0.368 |
| d13 | no | - | 0.000 |
| d14 | no | - | 0.128 |
| d15 | no | - | 0.180 |

## Limits

- The sample is very small: one question moves a metric by several points, so do not generalise.
- With only 12 chunks, hit@3 is easy to score even at random; read it against the baseline.
- Documents and questions were written together, by an author who knew how retrieval works.
