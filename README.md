# Interview Prep Assistant

One FastAPI application that combines three parts built from first principles, around one use case: preparing for placements and interviews.

| Part | What it does | Where |
|---|---|---|
| **RAG** | Answers questions from notes you load, with citations, or says it does not know | `/api/rag/*`, `app/rag` |
| **ReAct agent** | Thought, Action, Observation loop over small tools; one tool needs an approval step | `/api/agent/*`, `app/agent` |
| **MCP server** | Two tools and one resource over JSON-RPC 2.0, on stdio and a demo HTTP console | `/mcp/*`, `app/mcp_server` |

The parts share one note index. Documents you load through the RAG part are what the MCP `search_notes` tool searches, and the agent has a `search_notes` tool that asks the MCP server. So one question can go agent, MCP, RAG:

    "What do my notes say about quantifying impact?"
      -> agent picks search_notes
      -> MCP tools/call search_notes
      -> RAG index returns the best passages with their chunk ids

The RAG answer and the agent use a Groq LLM when `GROQ_API_KEY` is set and a deterministic fallback otherwise. Responses say which in a `mode` field. All company and study-group names in the sample data are fictional.

## Run it

Python 3.13.

    pip install -r requirements.txt
    copy .env.example .env        (Windows; use cp on Linux or macOS)
    uvicorn app.main:app --reload

Open http://127.0.0.1:8000/ for the three consoles, or /docs for Swagger. In `.env` set `API_KEY` to a long random value (send it as the `X-API-Key` header, or type it into the console), or set `ALLOW_NO_AUTH=true` for local use. Set `LOAD_SAMPLE_NOTES=true` to start with three short sample notes.

For an MCP client that launches servers as subprocesses (stdio, no API key; loads the sample notes unless `LOAD_SAMPLE_NOTES=false`):

    python -m app.mcp_server.stdio_server

The HTTP routes under `/mcp` exist for the web console. They are not the MCP Streamable HTTP transport, so do not point an MCP client at them.

## Layout

    app/main.py        the one application
    app/rag/           chunking, TF-IDF retrieval, citation check, generation
    app/agent/         ReAct loop, tools, approvals, rule-based fallback
    app/mcp_server/    JSON-RPC handling, tools, resources, stdio transport
    app/shared/        settings and the API key check
    tests/             one suite for everything
    eval/              rag, agent and e2e evaluations, with results
    docs/              testing notes and evaluation notes

## Tests

    pip install -r requirements-dev.txt
    python -m pytest -q -rs

No test calls an LLM. The suite includes a test that starts the stdio server and talks to it with the official MCP Python SDK client. CI (`.github/workflows/ci.yml`) runs the suite on Python 3.13 and fails on any skipped test.

## Measured results

Nothing here uses an LLM. Evaluation figures are copied from the results files under `eval/`. How each question set was written, and what that means for how far to trust it, is in `docs/evaluation.md`.

**RAG retrieval** (TF-IDF, 12 chunks, 15 questions per split, threshold 0.05; random ranking in brackets)

| Measure | Dev | Heldout |
|---|---|---|
| hit@1 | 0.833 (0.090) | 0.750 (0.097) |
| hit@3 | 1.000 (0.267) | 1.000 (0.284) |
| MRR | 0.917 (0.269) | 0.861 (0.279) |
| Unanswerable rejected by the threshold | 1/3 | 1/3 |
| Answerable wrongly rejected | 0/12 | 0/12 |

**Agent tool selection** (rule-based fallback only, 10 questions per split): tool and exact input 10/10 on dev and 9/10 on heldout. The rules were fixed against the dev failures, and the heldout set is not fully blind.

**End to end** (agent, MCP, RAG; answerable and not-covered questions): the agent called the notes tool exactly once on every question (8/8 dev, 12/12 heldout). The expected passage was returned for 5/6 answerable dev questions and 10/10 answerable heldout questions. None of the 4 not-covered questions (2 dev, 2 heldout) was answered with "no matching notes". The agent's answer is the top 3 of 12 chunks, so a random pick would contain the expected passage about 25% of the time. The heldout set was written after the dev results were seen and is not fully blind. Details: eval/e2e/results/.

| Check | Result |
|---|---|
| Test suite | 160 passed (RAG 35, agent 72, MCP 49 including 2 real-client, e2e question files 4) |
| End-to-end evaluation | run once on dev and once on heldout (eval/e2e/results/) |
| CI | passed on GitHub Actions (Python 3.13) after the merge of the single-application PR |
| LLM modes (RAG answers, agent steps) | not yet run |
| Docker | not yet run |

## Limitations

**Evaluation**
- The sets are very small. They are smoke measurements, not benchmarks, and one question moves a rate by several points.
- The questions and documents were written by authors who had read the code, and the corpus is six short documents.
- The agent's dev results are not independent evidence, and its heldout and end-to-end heldout sets are not fully blind.
- LLM answer quality and LLM tool selection are not measured at all.
- The MCP real-client test covers one SDK over stdio. Claude Desktop and the HTTP routes are not shown to work as MCP connections.

**Security**
- One shared API key: no users, rate limits or TLS. The stdio server has no key check.
- The agent's approval step is a demo gate: the caller who asks can also approve.
- Prompt delimiters reduce, but do not prevent, prompt injection from uploaded documents.
- The upload size limit is applied after the request body has been received.

**Function**
- All state is in memory: documents and pending approvals are lost on restart, and everyone with the key shares them. The HTTP app and the stdio server are separate processes with separate indexes.
- Retrieval is TF-IDF, so it matches words, not meaning. The relevance threshold is weak: unrelated questions that share common words still retrieve chunks, and the agent's notes search then returns them.
- `app/rag/embeddings.py` and `app/agent/loop.py` are unused teaching primitives.
- Citation checking confirms a cited chunk was retrieved, not that it supports the claim.
- The agent's fallback only handles questions that match its keyword rules, including a cue such as "my notes" for notes questions.
- The MCP server implements a subset of the protocol (no prompts, no stateless 2026 revision).

## More

`docs/testing-notes.md` lists the real bugs found and what guards against them. `docs/evaluation.md` describes the three evaluations.
