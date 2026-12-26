# ReAct Agent from Scratch - Interview Prep Assistant

A tool-using agent built from scratch: parses model decisions, dispatches tools, tracks state across turns, runs a bounded loop, pauses sensitive tools for approval, and can grade its own trajectory. Decisions come from an LLM (Groq) when a key is set, with a rule-based keyword fallback otherwise.

Tools: calculator, lookup, calculate_cgpa, check_eligibility (needs approval), check_resume_length, complexity_lookup.

## Running it

    pip install -r requirements.txt

Copy .env.example to .env. Set AGENT_API_KEY to a long random value, or set ALLOW_NO_AUTH=true for local use. For LLM-driven reasoning also add a Groq API key.

    uvicorn app.main:app --reload

Open http://127.0.0.1:8000/ for the UI, or /docs for Swagger. The UI has a field for the API key.

## API key

Routes under /api/agent/ need the header X-API-Key unless ALLOW_NO_AUTH=true. With no key configured and ALLOW_NO_AUTH unset, they all return 401. "/", "/api/status" and the Swagger pages do not need a key.

## Endpoints

- POST /api/agent/run - body: question (at most 2,000 characters), max_steps (1 to 8), approval_id (optional). Returns completed, awaiting_approval, or max_steps.
- POST /api/agent/evaluate - grades a trajectory against an expected tool-call path

## Approval flow

check_eligibility is not run on the first request. The response has status "awaiting_approval" with an approval_id, pending_tool and pending_input. Send the same question again with that approval_id and the server runs exactly the stored tool and input, then continues. (With ALLOW_NO_AUTH=true:)

    curl -X POST http://127.0.0.1:8000/api/agent/run -H "Content-Type: application/json" -d "{\"question\": \"Am I eligible with cgpa 8.32, min required 7.5?\"}"

    curl -X POST http://127.0.0.1:8000/api/agent/run -H "Content-Type: application/json" -d "{\"question\": \"Am I eligible with cgpa 8.32, min required 7.5?\", \"approval_id\": \"<from the first response>\"}"

An approval_id is stored in memory, expires after 10 minutes, works once, and only for the question it was issued for. A different tool or input needs its own approval.

**This is a demo gate, not user authentication.** The same caller that asks can approve; nothing checks that a human, or a different person, did so. Pending approvals are lost on restart and are not shared between server processes.

## LLM behaviour

Responses have a "mode" field: "llm" if every decision in the run came from the model, "rule_based_fallback" if any came from the keyword rules. The Groq client uses a 20-second timeout and one retry. A failed call is logged with the exception type only.

## Tests

    python -m pytest -q

Tests never call a real LLM. TESTING_NOTES.md documents one bug found in this project (natural-language eligibility questions), plus one from the companion RAG project.

## Evaluation

20 fictional questions (10 dev, 10 heldout). It measures the **rule-based fallback**, not the LLM.

    python -m eval.run_eval --split dev
    python -m eval.run_eval --split heldout --confirm-final

Reports are written to eval/results/.

### Measured results

Rule-based fallback only, no LLM. 10 questions per split. Copied from eval/results/dev.md and heldout.md.

| Measure | Dev | Heldout |
|---|---|---|
| Tool and exact input | 10/10 | 9/10 |
| Tool only, input ignored | 10/10 | 9/10 |

- Dev: the rules were fixed against the dev failures, so this only shows that those fixes work.
- Heldout: the one miss is a question phrased without the word "eligible", a known limitation of the keyword rules. The set is not fully blind; see eval/README.md.
- The LLM mode of the agent was not evaluated (not yet run).

## Code layout

app/ folder contains:
- parser.py - parses model text into a decision
- dispatch.py - base tool registry
- state.py - scratchpad and trajectory per turn
- loop.py - bounded control loop (teaching primitive: the live agent does not call run_react_loop)
- authorize.py - permission check before dispatch
- policies.py - which tools need approval
- approvals.py - pending approval store
- auth.py - API key check
- evaluation.py - trajectory grading, strict or ordered_subset
- generation.py - LLM step generation plus fallback
- complexities.py - algorithm names and complexities
- agent.py - the live agent loop
- main.py - FastAPI app
- static/index.html - the web UI
