# RAG retrieval evaluation: heldout

No LLM was used. This measures TF-IDF retrieval and the relevance threshold only.

- Run date: 2026-12-26
- Corpus: 6 fictional documents, 12 chunks
- Questions: 15 (12 answerable, 3 unanswerable)
- Relevance threshold: 0.05

## Ranking (answerable questions, before the threshold)

| Metric | TF-IDF | Random ranking (expected) |
|---|---|---|
| hit@1 | 0.750 | 0.097 |
| hit@3 | 1.000 | 0.284 |
| MRR | 0.861 | 0.279 |

## Threshold

- Unanswerable questions rejected: 1/3
- Answerable questions wrongly rejected: 0/12

## Per question

| id | answerable | rank of first relevant chunk | top score |
|---|---|---|---|
| h01 | yes | 1 | 0.223 |
| h02 | yes | 2 | 0.104 |
| h03 | yes | 1 | 0.203 |
| h04 | yes | 2 | 0.274 |
| h05 | yes | 1 | 0.154 |
| h06 | yes | 1 | 0.515 |
| h07 | yes | 1 | 0.379 |
| h08 | yes | 1 | 0.407 |
| h09 | yes | 3 | 0.144 |
| h10 | yes | 1 | 0.367 |
| h11 | yes | 1 | 0.125 |
| h12 | yes | 1 | 0.322 |
| h13 | no | - | 0.125 |
| h14 | no | - | 0.000 |
| h15 | no | - | 0.186 |

## Limits

- The sample is very small: one question moves a metric by several points, so do not generalise.
- With only 12 chunks, hit@3 is easy to score even at random; read it against the baseline.
- Documents and questions were written together, by an author who knew how retrieval works.
