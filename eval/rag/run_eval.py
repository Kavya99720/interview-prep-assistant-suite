"""Retrieval-only evaluation. No LLM is called.

    python -m eval.rag.run_eval --split dev [--min-score X]
    python -m eval.rag.run_eval --split heldout --confirm-final --min-score X

Choose the threshold from the dev report. The heldout run is meant to happen
once; running it again requires --force, and the report records that.
"""
import argparse
import json
import math
import sys
from datetime import date
from pathlib import Path

from app.rag import pipeline

from app.shared import settings

EVAL_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVAL_DIR / "results"
PLACEHOLDER = "NOT YET RUN"
SWEEP = [0.0, 0.02, 0.05, 0.08, 0.1, 0.15, 0.2, 0.25, 0.3]


def load_questions(split: str) -> list:
    questions = json.loads((EVAL_DIR / "questions.json").read_text(encoding="utf-8"))
    return [q for q in questions if q["split"] == split]


def ingest_corpus() -> tuple[int, int]:
    """Loads the eval documents. Returns (documents, chunks)."""
    pipeline.reset_store()
    paths = sorted((EVAL_DIR / "docs").glob("*.txt"))
    total = 0
    for path in paths:
        total = pipeline.ingest_document(path.read_text(encoding="utf-8"), path.stem)["total_chunks"]
    return len(paths), total


def _normalise(text: str) -> str:
    return " ".join(text.lower().split())


def is_relevant(chunk: dict, question: dict) -> bool:
    return chunk["source"] == question["source"] and _normalise(question["key_phrase"]) in _normalise(chunk["text"])


def random_baseline(total: int, relevant: int) -> tuple[float, float, float]:
    """Exact expected hit@1, hit@3 and reciprocal rank for a random ordering."""
    hit_at = lambda k: 1 - math.comb(total - relevant, k) / math.comb(total, k)
    expected_rr, none_so_far = 0.0, 1.0
    for rank in range(1, total - relevant + 2):
        remaining = total - rank + 1
        expected_rr += none_so_far * (relevant / remaining) / rank
        none_so_far *= (remaining - relevant) / remaining
    return hit_at(1), hit_at(min(3, total)), expected_rr


def evaluate(questions: list, total_chunks: int) -> list:
    rows = []
    for question in questions:
        ranked = pipeline.rank(question["question"], total_chunks)
        row = {"id": question["id"], "answerable": question["key_phrase"] is not None,
               "top_score": ranked[0]["score"]}
        if row["answerable"]:
            relevant_ranks = [i for i, c in enumerate(ranked, 1) if is_relevant(c, question)]
            if not relevant_ranks:
                raise SystemExit(f"{question['id']}: key phrase is not inside any chunk of its source.")
            first = relevant_ranks[0]
            row["first_rank"] = first
            row["model"] = (float(first <= 1), float(first <= 3), 1 / first)
            row["random"] = random_baseline(total_chunks, len(relevant_ranks))
        rows.append(row)
    return rows


def _mean(values: list) -> float:
    return sum(values) / len(values)


def rejection_counts(rows: list, threshold: float) -> tuple[str, str]:
    """A question is rejected when no chunk reaches the threshold."""
    unanswerable = [r for r in rows if not r["answerable"]]
    answerable = [r for r in rows if r["answerable"]]
    rejected = lambda group: f"{sum(r['top_score'] < threshold for r in group)}/{len(group)}"
    return rejected(unanswerable), rejected(answerable)


def report(split: str, rows: list, documents: int, chunks: int, threshold: float, forced: bool) -> str:
    answerable = [r for r in rows if r["answerable"]]
    lines = [
        f"# RAG retrieval evaluation: {split}",
        "",
        "No LLM was used. This measures TF-IDF retrieval and the relevance threshold only.",
        "",
        f"- Run date: {date.today().isoformat()}" + (" (re-run with --force)" if forced else ""),
        f"- Corpus: {documents} fictional documents, {chunks} chunks",
        f"- Questions: {len(rows)} ({len(answerable)} answerable, {len(rows) - len(answerable)} unanswerable)",
        f"- Relevance threshold: {threshold}",
        "",
        "## Ranking (answerable questions, before the threshold)",
        "",
        "| Metric | TF-IDF | Random ranking (expected) |",
        "|---|---|---|",
    ]
    for index, name in enumerate(["hit@1", "hit@3", "MRR"]):
        model = _mean([r["model"][index] for r in answerable])
        random = _mean([r["random"][index] for r in answerable])
        lines.append(f"| {name} | {model:.3f} | {random:.3f} |")

    unanswerable_rejected, answerable_rejected = rejection_counts(rows, threshold)
    lines += [
        "",
        "## Threshold",
        "",
        f"- Unanswerable questions rejected: {unanswerable_rejected}",
        f"- Answerable questions wrongly rejected: {answerable_rejected}",
    ]
    if split == "dev":
        lines += ["", "| Threshold | Unanswerable rejected | Answerable wrongly rejected |", "|---|---|---|"]
        for value in SWEEP:
            lines.append("| {} | {} | {} |".format(value, *rejection_counts(rows, value)))

    lines += ["", "## Per question", "", "| id | answerable | rank of first relevant chunk | top score |",
              "|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {'yes' if r['answerable'] else 'no'} | "
                     f"{r.get('first_rank', '-')} | {r['top_score']:.3f} |")
    lines += [
        "",
        "## Limits",
        "",
        f"- The sample is very small: one question moves a metric by several points, so do not generalise.",
        f"- With only {chunks} chunks, hit@3 is easy to score even at random; read it against the baseline.",
        "- Documents and questions were written together, by an author who knew how retrieval works.",
    ]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["dev", "heldout"], default="dev")
    parser.add_argument("--min-score", type=float)
    parser.add_argument("--confirm-final", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    output = RESULTS_DIR / f"{args.split}.md"
    forced = False
    if args.split == "heldout":
        if not args.confirm_final or args.min_score is None:
            parser.error("the heldout run needs --confirm-final and --min-score (chosen from the dev report)")
        if output.exists() and PLACEHOLDER not in output.read_text(encoding="utf-8"):
            if not args.force:
                parser.error(f"{output} already holds results; heldout runs once (--force to override)")
            forced = True

    threshold = settings.RELEVANCE_THRESHOLD if args.min_score is None else args.min_score
    documents, chunks = ingest_corpus()
    rows = evaluate(load_questions(args.split), chunks)
    text = report(args.split, rows, documents, chunks, threshold, forced)
    RESULTS_DIR.mkdir(exist_ok=True)
    output.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
