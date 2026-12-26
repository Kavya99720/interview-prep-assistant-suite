"""Tool-selection evaluation of the rule-based fallback. No LLM is called.

    python -m eval.agent.run_eval --split dev
    python -m eval.agent.run_eval --split heldout --confirm-final

The heldout run is meant to happen once; running it again requires --force,
and the report records that. There is no --min-score: the agent has no score
threshold to tune.
"""
import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from app.agent.runner import run_agent
from app.agent.evaluation import evaluate_trajectory

EVAL_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVAL_DIR / "results"
PLACEHOLDER = "NOT YET RUN"
MAX_STEPS = 5
HELDOUT_PROVENANCE = [
    "- The original heldout set was discarded because its author had also written the fallback rules. "
    "The replacement set of 10 questions was written by the assistant in the chat, which had read the "
    "original fallback code and a short description of the revised rules (not the revised code), and "
    "did not run the questions before they were fixed. The set is therefore not fully blind.",
]


def load_questions(split: str) -> list:
    questions = json.loads((EVAL_DIR / "questions.json").read_text(encoding="utf-8"))
    return [q for q in questions if q["split"] == split]


def actual_calls(question: str) -> list:
    """Runs the agent, approving gated tools automatically, and returns its calls."""
    result = run_agent(question, MAX_STEPS)
    for _ in range(MAX_STEPS):
        if result["status"] != "awaiting_approval":
            break
        result = run_agent(question, MAX_STEPS, result["approval_id"])
    return [{"action": s["action"], "action_input": s["action_input"]} for s in result["trajectory"]]


def _names_only(calls: list) -> list:
    return [{"action": c["action"], "action_input": ""} for c in calls]


def evaluate(questions: list) -> list:
    rows = []
    for question in questions:
        actual, expected = actual_calls(question["question"]), question["expected_calls"]
        exact = evaluate_trajectory(actual, expected, "strict", MAX_STEPS)["passed"]
        tools = evaluate_trajectory(_names_only(actual), _names_only(expected), "strict", MAX_STEPS)["passed"]
        rows.append({"id": question["id"], "exact": exact, "tools": tools, "actual": actual})
    return rows


def report(split: str, rows: list, forced: bool) -> str:
    total = len(rows)
    lines = [
        f"# Agent tool-selection evaluation: {split}",
        "",
        "No LLM was used. This measures the **rule-based fallback**, not the LLM agent.",
        "",
        f"- Run date: {date.today().isoformat()}" + (" (re-run with --force)" if forced else ""),
        f"- Questions: {total} (fictional)",
        *(HELDOUT_PROVENANCE if split == "heldout" else []),
        "",
        "| Measure (strict trajectory match) | Passed |",
        "|---|---|",
        f"| Tool and exact input | {sum(r['exact'] for r in rows)}/{total} |",
        f"| Tool only, input ignored | {sum(r['tools'] for r in rows)}/{total} |",
        "",
        "## Per question",
        "",
        "| id | tool and input | tool only | calls made |",
        "|---|---|---|---|",
    ]
    for r in rows:
        calls = "; ".join(f"{c['action']}({c['action_input']})" for c in r["actual"]) or "none"
        lines.append(f"| {r['id']} | {'pass' if r['exact'] else 'fail'} | "
                     f"{'pass' if r['tools'] else 'fail'} | {calls.replace('|', '/')} |")
    lines += [
        "",
        "## Limits",
        "",
        "- The set is still small; one question moves the pass rate a lot, so do not generalise.",
        *(["- The dev questions were written by someone who had read the fallback rules, "
           "which were later changed to fix dev failures."] if split == "dev" else []),
        "- The lookup tool is not covered.",
        "- Gated calls are approved automatically.",
    ]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["dev", "heldout"], default="dev")
    parser.add_argument("--confirm-final", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    output = RESULTS_DIR / f"{args.split}.md"
    forced = False
    if args.split == "heldout":
        if not args.confirm_final:
            parser.error("the heldout run needs --confirm-final")
        if output.exists() and PLACEHOLDER not in output.read_text(encoding="utf-8"):
            if not args.force:
                parser.error(f"{output} already holds results; heldout runs once (--force to override)")
            forced = True

    os.environ.pop("GROQ_API_KEY", None)  # keep this a fallback-only measurement
    text = report(args.split, evaluate(load_questions(args.split)), forced)
    RESULTS_DIR.mkdir(exist_ok=True)
    output.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
