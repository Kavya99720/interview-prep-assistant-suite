# AI Placement & Interview Prep Assistant

Three small agentic-system components written from first principles, around one use case: preparing for placements and interviews. Each is an independent FastAPI service. They do not call each other.

| Service | What it does | Main routes |
|---|---|---|
| **1. RAG from scratch** | Answers questions from your own prep notes with citations, or says it doesn't know | /api/rag/ingest, /upload, /query, /evaluate |
| **2. ReAct agent from scratch** | Thought, Action, Observation loop over small tools, with an approval step for one of them | /api/agent/run, /evaluate |
| **3. MCP server from scratch** | Two tools and one resource over JSON-RPC 2.0, on stdio and a demo HTTP console | python -m app.stdio_server, /mcp/* |

Services 1 and 2 use a Groq LLM when GROQ_API_KEY is set and a deterministic fallback otherwise. Their responses say which in a "mode" field. All company and study-group names in sample data are fictional.

## Run a service

Python 3.13. Each folder is self-contained:

    cd 1-rag-from-scratch          # or 2-react-agent-from-scratch, 3-mcp-server-from-scratch
    pip install -r requirements.txt
    uvicorn app.main:app --reload

Open http://127.0.0.1:8000/ for the web page or /docs for Swagger. Run one at a time, or give each its own --port.

For services 1 and 2, first copy .env.example to .env. The API routes need an X-API-Key header matching RAG_API_KEY or AGENT_API_KEY, unless ALLOW_NO_AUTH=true. The service 3 console has no authentication.

## Tests

With the three requirements.txt files installed:

    python run_tests.py

It runs pytest -q in each folder and fails if any suite fails. Tests do not call an LLM. The MCP real-client test is separate and needs its own virtual environment; see 3-mcp-server-from-scratch/README.md. CI (.github/workflows/ci.yml) runs all of it on Python 3.13 and treats a skipped test as a failure.

## Measured results

Nothing below uses an LLM. Evaluation figures are copied from the results files in each eval/results/ folder. Test results are as pytest reported them.

**RAG retrieval** (TF-IDF, 12 chunks, 15 questions per split, threshold 0.05; random ranking in brackets)

| Measure | Dev | Heldout |
|---|---|---|
| hit@1 | 0.833 (0.090) | 0.750 (0.097) |
| hit@3 | 1.000 (0.267) | 1.000 (0.284) |
| MRR | 0.917 (0.269) | 0.861 (0.279) |
| Unanswerable rejected by the threshold | 1/3 | 1/3 |
| Answerable wrongly rejected | 0/12 | 0/12 |

The threshold is a weak guard: unanswerable questions that share words with the notes still retrieve chunks. The model's "I don't know" and the citation check are not measured.

**Agent tool selection** (rule-based fallback only, 10 questions per split)

| Measure | Dev | Heldout |
|---|---|---|
| Tool and exact input | 10/10 | 9/10 |

The rules were fixed against the dev failures, so the dev figure only shows those fixes. The heldout miss is a question phrased without the word "eligible". The LLM mode was not evaluated.

**Tests and other checks**

| Check | Result |
|---|---|
| 1-rag test suite | 35 passed |
| 2-react test suite | 67 passed |
| 3-mcp real client (official MCP Python SDK over stdio: initialize, list tools, call a tool, read a resource) | 2 passed |
| 3-mcp main test suite | not yet run |
| CI | not yet run |
| LLM modes of services 1 and 2 | not yet run |
| Docker | not yet run |

To rerun an evaluation, from inside the service folder:

    python -m eval.run_eval --split dev

Heldout runs take --confirm-final (RAG also --min-score) and refuse to run twice without --force.

## Limitations

**Evaluation**
- The sets are very small (30 retrieval questions, 20 agent questions). They are smoke measurements, not benchmarks.
- The retrieval questions and documents were written together, by an author who had read the code.
- The agent's dev results are not independent evidence, and its heldout set is not fully blind (2-react-agent-from-scratch/eval/README.md).
- The retrieval corpus is six short documents; these figures say nothing about a larger one.
- LLM answer quality and LLM tool selection are not measured at all.
- The MCP real-client result covers one SDK over stdio. Claude Desktop and the HTTP endpoints are not shown to work as MCP connections.

**Security**
- The API key is one shared secret. There are no users, rate limits or TLS.
- The agent's approval step is a demo gate: the caller who asks can also approve.
- Prompt delimiters reduce, but do not prevent, prompt injection from uploaded documents.
- The upload size limit is applied after the request body has been received.

**Function**
- All state is in memory: documents and pending approvals are lost on restart, and everyone with the key shares them.
- Retrieval is TF-IDF, so it matches words, not meaning. embeddings.py in service 1 is an unused teaching primitive.
- Citation checking confirms a cited chunk was retrieved, not that it supports the claim.
- run_react_loop in service 2 is a teaching primitive; the live agent has its own loop.
- The agent's fallback only handles questions that match its keyword rules; an eligibility question without the word "eligible" is missed.
- The MCP server implements a subset of the protocol (no 2026-07-28 stateless revision, no prompts). Its HTTP routes are not the MCP Streamable HTTP transport.
- Dependency versions are only partly pinned.

## Notes

Each service has a TESTING_NOTES.md describing problems found while building it.
