# Evaluation

Three small evaluations, all on the six fictional documents in `eval/rag/docs`. None uses an LLM. Each has a dev split, used while building, and a heldout split, run once at the end with `--confirm-final`. A second heldout run needs `--force` and the report records it. Results are written to `results/` next to each script; a file that says `NOT YET RUN` has not been run.

    python -m eval.rag.run_eval --split dev
    python -m eval.rag.run_eval --split heldout --confirm-final --min-score 0.05
    python -m eval.agent.run_eval --split dev
    python -m eval.agent.run_eval --split heldout --confirm-final
    python -m eval.e2e.run_eval --split dev
    python -m eval.e2e.run_eval --split heldout --confirm-final

## RAG retrieval (`eval/rag`)

15 questions per split: 12 answerable, 3 not covered by the documents. Measures whether the right chunk is ranked first (hit@1), in the top 3 (hit@3), and its reciprocal rank (MRR), against the exact expected value for a random ordering. The relevance threshold is swept on dev only.

The questions and documents were written together by someone who had read the code. The corpus is six short documents (12 chunks), so the figures say nothing about a larger one.

## Agent tool selection (`eval/agent`)

10 questions per split. The agent runs on its rule-based fallback and the expected tool call and exact input are compared. This does not measure the LLM mode.

- dev: written by someone who had read the fallback rules. The rules were later changed to fix dev failures, so dev is not independent evidence.
- heldout: the original set was discarded because its author had also written the fallback rules. The replacement 10 questions were written by the assistant in the chat, which had read the original fallback code and a short description of the revised rules (not the revised code), and did not run the questions before they were fixed. The set is therefore not fully blind.
- The `lookup` tool is not covered, and gated calls are approved automatically, so the approval step is not measured.
- Adding the `search_notes` rule did not change either result: dev 10/10 and heldout 9/10 were re-checked after the change (the one miss is h08, a question with no word like "eligible").

## End to end (`eval/e2e`)

Question, agent, MCP `search_notes`, RAG index. 8 dev questions (6 answerable, 2 not covered) and 12 heldout questions (10 answerable, 2 not covered). Measures that the agent calls the notes tool exactly once, that the expected passage comes back, and that a not-covered question gets "No matching notes found."

- The agent's answer is the retrieved text, so this checks the plumbing and retrieval, not answer quality.
- Every question contains a cue such as "my notes", because that is what the fallback rule looks for.
- The heldout questions were written after the dev results were seen. They were only checked for reaching the notes tool, never for what the tool returned. They are not fully blind.
- A first draft of the heldout set was run once by mistake while checking routing; it was discarded and replaced with new questions.
- Expect misses on the not-covered questions: the relevance threshold (0.05) is weak, as the RAG evaluation shows.
- Results are in eval/e2e/results. A hit means the expected phrase appears in the top 3 retrieved chunks out of 12 (about 25% for a random pick); the threshold rejected none of the not-covered questions.
