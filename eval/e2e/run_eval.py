"""End-to-end evaluation: question -> agent -> MCP search_notes -> RAG index.

    python -m eval.e2e.run_eval --split dev
    python -m eval.e2e.run_eval --split heldout --confirm-final

The six documents in eval/rag/docs are loaded, then each question goes to the
agent. No LLM is called: the agent runs on its rule-based fallback, so this
measures the plumbing and the retrieval behind it, not answer quality. The
agent's answer is the text the notes tool returned, so a question counts as a
hit when that text contains the expected phrase from the right document.

Nothing is tuned here: the relevance threshold is the shared default. The
heldout run is meant to happen once (--force to repeat; the report records it).
"""
import argparse
import json
import os
from datetime import date
from pathlib import Path

from app.agent.runner import run_agent
from app.rag import pipeline
from app.shared import settings
from eval.rag.run_eval import ingest_corpus

EVAL_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVAL_DIR / "results"
PLACEHOLDER = "NOT YET RUN"
MAX_STEPS = 5
NO_MATCH = "No matching notes found."
HELDOUT_PROVENANCE = (
    "- The heldout questions were written by the assistant in the chat, after it had seen the dev results "
    "and knew how the agent's fallback routes questions. It only checked that each question reaches the notes "
    "tool, never what the tool returned for them. The set is therefore not fully blind."
)


def load_questions(split: str) -> list:
    questions = json.loads((EVAL_DIR / "questions.json").read_text(encoding="utf-8"))
    return [q for q in questions if q["split"] == split]


def _normalise(text: str) -> str:
    return " ".join(text.lower().split())


def evaluate(questions: list) -> list:
    rows = []
    for q in questions:
        result = run_agent(q["question"], MAX_STEPS)
        calls = [s["action"] for s in result["trajectory"]]
        answer = result["answer"]
        answerable = q["key_phrase"] is not None
        rows.append({
            "id": q["id"],
            "answerable": answerable,
            "tool_ok": calls == ["search_notes"],
            "hit": answerable and _normalise(q["key_phrase"]) in _normalise(answer),
            "rejected": (not answerable) and answer == NO_MATCH,
            "top": answer.split("]", 1)[0].lstrip("[") if answer.startswith("[") else "none",
        })
    return rows


def report(split: str, rows: list, documents: int, chunks: int, forced: bool) -> str:
    answerable = [r for r in rows if r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]
    lines = [
        f"# End-to-end evaluation: {split}",
        "",
        "Path: question -> agent -> MCP `search_notes` -> RAG index. No LLM was used (rule-based agent fallback).",
        "",
        f"- Run date: {date.today().isoformat()}" + (" (re-run with --force)" if forced else ""),
        f"- Corpus: {documents} fictional documents, {chunks} chunks; relevance threshold {settings.RELEVANCE_THRESHOLD}",
        f"- Questions: {len(rows)} ({len(answerable)} answerable, {len(unanswerable)} not covered by the notes)",
        *([HELDOUT_PROVENANCE] if split == "heldout" else []),
        "",
        "| Measure | Result |",
        "|---|---|",
        f"| Agent called `search_notes` exactly once | {sum(r['tool_ok'] for r in rows)}/{len(rows)} |",
        f"| Answerable: expected passage returned | {sum(r['hit'] for r in answerable)}/{len(answerable)} |",
        f"| Not covered: correctly answered \"no matching notes\" | {sum(r['rejected'] for r in unanswerable)}/{len(unanswerable)} |",
        "",
        "## Per question",
        "",
        "| id | tool call | outcome | first chunk returned |",
        "|---|---|---|---|",
    ]
    for r in rows:
        outcome = ("hit" if r["hit"] else "miss") if r["answerable"] else ("rejected" if r["rejected"] else "returned passages")
        lines.append(f"| {r['id']} | {'ok' if r['tool_ok'] else 'wrong'} | {outcome} | {r['top']} |")
    lines += [
        "",
        "## Limits",
        "",
        "- Small sets: one question moves a rate by 5 to 10 points.",
        "- Every question contains a cue such as \"my notes\", because that is what the fallback rule looks for; "
        "questions without a cue are not covered.",
        "- The answer is the retrieved text, not a written answer; this does not measure answer quality.",
        "- The weak relevance threshold lets unrelated questions through (see eval/rag results); expect misses on the not-covered questions.",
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

    os.environ.pop("GROQ_API_KEY", None)
    documents, chunks = ingest_corpus()
    text = report(args.split, evaluate(load_questions(args.split)), documents, chunks, forced)
    pipeline.reset_store()
    RESULTS_DIR.mkdir(exist_ok=True)
    output.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
