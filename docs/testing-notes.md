# Testing notes

Problems found while building and reviewing this project, and the tests that now guard against them.

## Found by running realistic input

**Citation ids broke on periods in file names (RAG).** Chunk ids were built as `source-N`, so a file called `dsa-notes.txt` gave `dsa-notes.txt-1`. The citation check only accepts letters, digits, `_` and `-`, so it read `[dsa-notes.txt-1]` as `dsa-notes`, flagged a correct citation as invented, and the pipeline answered "I don't know" to an in-scope question. Caught by ingesting a realistic file name through the API instead of the short ids the unit tests used. Fix: sanitise the source name before building the id. Regression test in `tests/rag/test_rag.py`.

**Eligibility question silently used `0,0` (agent).** "Am I eligible with cgpa 8.32, min required 7.5?" returned `not_eligible`: the first extraction rule expected two numbers next to each other, found none, and fell back to a default, which gave a confident wrong answer. Visible in the `trajectory` field (`action_input: "0,0"`). The extraction was later rewritten to pick the CGPA and the minimum from cue words in each clause (`app/agent/generation.py`), and the tests check the exact tool input, not only the final answer.

**Global state leaked between tests.** `pipeline.py` keeps documents in a module-level store, and the agent keeps pending approvals in memory. `tests/conftest.py` resets both around every test.

## Found by review

- `overlap >= chunk_size` made the chunking loop never advance. It is now rejected.
- Text made only of stop words crashed the vectorizer (HTTP 500). It is now a 400.
- `/api/rag/evaluate` crashed when nothing was ingested. It is now a 409.
- Two sources whose names differ only in punctuation shared chunk ids. Ids are now suffixed.
- Re-ingesting a source appended duplicate chunks. It now replaces them.
- An LLM failure was swallowed silently. It now falls back visibly: responses carry a `mode` of `llm`, `extractive_fallback` or `rule_based_fallback`, and only the exception type is logged.
- The agent approved its own gated tool call. The approval is now an `approval_id` issued by the server, valid for 600 seconds and bound to the exact tool and input.
- `max_steps` and upload size had no upper limit. Both are capped in `app/shared/settings.py`.

## Found by testing the MCP server with a real client

The first tests only checked the server against itself. Reading the official `mcp` Python SDK and running its client over stdio showed seven deviations, all fixed: an unsupported protocol version in `initialize`, capabilities sent as booleans instead of objects, notifications answered with errors, no `ping`, an unneeded `server/discover` method, HTTP notifications answered with a body instead of 202, and no stdio transport. `tests/mcp_server/test_real_client.py` starts the server as a subprocess and talks to it with the SDK client.

A guard worth keeping: the argument validator rejects booleans for `"number"` arguments, because `isinstance(True, int)` is true in Python (`test_boolean_rejected_as_number`).

## How the three parts are tested together

- `tests/mcp_server/test_integration.py` (class `TestMCPOverSharedNotes`) ingests a document through `/api/rag` and finds it through the MCP `search_notes` tool and the `prep://notes/all` resource.
- `tests/agent/test_notes_tool.py` ingests a document and asks the agent about it; the agent's `search_notes` tool reaches the index through the MCP request handler. That call is in-process, not over a transport; the real-client test covers the transport.
- `eval/e2e` runs the same path on 20 questions; see `evaluation.md`.

## Running

    pip install -r requirements-dev.txt
    python -m pytest -q -rs

No test calls an LLM or needs a `.env`.
