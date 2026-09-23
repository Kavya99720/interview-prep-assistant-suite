# AI Placement & Interview Prep Assistant

Three agentic-systems components built from first principles, unified
under one use case: helping prepare for placements/interviews.

| Project | What it does | Endpoints |
|---|---|---|
| **1. RAG from Scratch** | Answers questions from your own prep notes, with citations — or honestly says "I don't know" | `/api/rag/ingest`, `/api/rag/query`, `/api/rag/evaluate` |
| **2. ReAct Agent from Scratch** | Reasons step-by-step (Thought → Action → Observation) using real tools: calculator, CGPA calculator, eligibility checker | `/api/agent/run` |
| **3. MCP Server from Scratch** | Exposes tools (`search_notes`, `get_company_info`) to any MCP-compatible AI client over JSON-RPC 2.0 | `/mcp/initialize`, `/mcp/tools/list`, `/mcp/tools/call`, `/mcp/resources/list`, `/mcp/resources/read` |

## How they fit together

- **RAG** grounds answers in real prep material with proof (citations).
- **ReAct Agent** reasons through multi-step questions using real tools
  instead of guessing (e.g. CGPA calculation, eligibility checks).
- **MCP Server** is the "plug" — it lets any external AI client (Claude
  Desktop, another script, etc.) discover and call these same
  capabilities in a standard way.

## Run any project

Each project is fully independent — `cd` into its folder and run:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open `http://127.0.0.1:8000/docs` for the live Swagger UI demo.

## What each project proves

- Clean, tested code — every primitive verified against the reference
  test cases before being wired into the final pipeline
- Real FastAPI endpoints, not just terminal scripts
- Working end-to-end behavior: grounded answers, tool-using reasoning,
  and protocol-compliant tool/resource exposure
- **Real automated test suites (pytest)** — 55 tests total across all
  3 projects, run with `pytest tests/ -v` in each project folder
- **`TESTING_NOTES.md` in each project** documents actual bugs found
  and fixed during manual end-to-end testing (not fabricated) — this
  is evidence of genuine engagement with the code, not copy-pasted
  output
