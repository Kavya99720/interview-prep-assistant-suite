# Agent tool-selection evaluation

Measures the **rule-based fallback**, not the LLM agent. No LLM is called. Each question has the expected tool call(s) with exact input; an empty list means no tool call is expected.

    python -m eval.run_eval --split dev
    python -m eval.run_eval --split heldout --confirm-final

The heldout run is meant to happen once; running it again needs --force, and the report records that.

## Where the questions come from

- **dev (10):** written by an author who had read the fallback's keyword rules. The fallback was later changed in response to dev failures, so dev results are not independent evidence.
- **heldout (10):** The original heldout set was discarded because its author had also written the fallback rules. The replacement set of 10 questions was written by the assistant in the chat, which had read the original fallback code and a short description of the revised rules (not the revised code), and did not run the questions before they were fixed. The set is therefore not fully blind.

## Limits

- The set is still small: one question moves a pass rate a lot, so do not generalise.
- The lookup tool is not covered.
- Gated calls are approved automatically, so the approval step itself is not measured.
