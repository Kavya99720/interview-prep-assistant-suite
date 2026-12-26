"""Checks on the end-to-end question files; the evaluation itself is run by hand."""
import json

from eval.e2e import run_eval
from eval.rag.run_eval import EVAL_DIR as RAG_EVAL_DIR


def test_every_key_phrase_is_in_its_document():
    for q in json.loads((run_eval.EVAL_DIR / "questions.json").read_text(encoding="utf-8")):
        if q["key_phrase"] is None:
            continue
        text = (RAG_EVAL_DIR / "docs" / f"{q['source']}.txt").read_text(encoding="utf-8")
        assert run_eval._normalise(q["key_phrase"]) in run_eval._normalise(text), q["id"]


def test_split_sizes_and_unique_ids():
    dev, held = run_eval.load_questions("dev"), run_eval.load_questions("heldout")
    assert (len(dev), len(held)) == (8, 12)
    ids = [q["id"] for q in dev + held]
    assert len(ids) == len(set(ids))


def test_every_question_reaches_the_notes_tool(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    run_eval.ingest_corpus()
    for q in run_eval.load_questions("dev") + run_eval.load_questions("heldout"):
        assert run_eval.evaluate([q])[0]["tool_ok"], q["id"]


def test_heldout_needs_confirmation():
    import pytest
    with pytest.raises(SystemExit):
        run_eval.main(["--split", "heldout"])
