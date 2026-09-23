# ReAct Agent from Scratch - Interview Prep Assistant

A tool-using agent built from scratch: parses model decisions, dispatches tools, tracks state across turns, runs a bounded loop, gates sensitive tools behind approval, and can grade its own trajectory. Decisions come from a real LLM (Groq) when a key is set, with a rule-based fallback otherwise.

Tools: calculator, lookup, calculate_cgpa, check_eligibility (needs approval), check_resume_length, complexity_lookup.

## Running it

pip install -r requirements.txt

For LLM-driven reasoning, copy .env.example to .env and add a Groq API key. Without it, the agent still works using keyword-based rules.

uvicorn app.main:app --reload

Open http://127.0.0.1:8000/ for the UI, or /docs for Swagger.

## Tests

pytest tests/ -v

28 tests. TESTING_NOTES.md has 8 real bugs found and fixed while building and testing this, including a couple that only showed up with the actual LLM running and not the fallback.

## Endpoints

- POST /api/agent/run - body: question, max_steps, approved_tools. Returns completed, awaiting_approval, or max_steps.
- POST /api/agent/evaluate - grades a trajectory against an expected tool-call path

## Code layout

app/ folder contains:
- parser.py - parses model text into a decision
- dispatch.py - base tool registry
- state.py - scratchpad and trajectory per turn
- loop.py - bounded control loop primitive
- authorize.py - permission check before dispatch
- policies.py - which tools need approval
- evaluation.py - trajectory grading, strict or ordered_subset
- generation.py - LLM step generation plus fallback
- agent.py - the live agent loop
- main.py - FastAPI app
- static/index.html - the web UI

## Example

Eligibility needs approval first:
curl -X POST http://127.0.0.1:8000/api/agent/run -H "Content-Type: application/json" -d "{\"question\": \"Am I eligible with cgpa 8.32, min required 7.5?\"}"

Then approve and re-run:
curl -X POST http://127.0.0.1:8000/api/agent/run -H "Content-Type: application/json" -d "{\"question\": \"Am I eligible with cgpa 8.32, min required 7.5?\", \"approved_tools\": [\"check_eligibility\"]}"
