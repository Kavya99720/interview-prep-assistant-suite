"""Checks the eval set and the run rules. Computes no retrieval metrics."""
import pytest

from app.rag import pipeline
from eval.rag import run_eval


@pytest.fixture(autouse=True)
def clean_store():
    yield
    pipeline.reset_store()


def test_split_sizes_and_unanswerable_count():
    for split in ("dev", "heldout"):
        questions = run_eval.load_questions(split)
        assert len(questions) == 15
        assert sum(q["key_phrase"] is None for q in questions) == 3


def test_every_key_phrase_is_inside_a_chunk_of_its_source():
    _, total = run_eval.ingest_corpus()
    chunks = pipeline.rank("anything", total)
    for split in ("dev", "heldout"):
        for question in run_eval.load_questions(split):
            if question["key_phrase"]:
                assert any(run_eval.is_relevant(c, question) for c in chunks), question["id"]


def test_heldout_needs_confirmation_and_a_score():
    with pytest.raises(SystemExit):
        run_eval.main(["--split", "heldout"])
    with pytest.raises(SystemExit):
        run_eval.main(["--split", "heldout", "--confirm-final"])


def test_heldout_refuses_a_second_run(tmp_path, monkeypatch):
    monkeypatch.setattr(run_eval, "RESULTS_DIR", tmp_path)
    (tmp_path / "heldout.md").write_text("earlier results", encoding="utf-8")
    with pytest.raises(SystemExit):
        run_eval.main(["--split", "heldout", "--confirm-final", "--min-score", "0.05"])


def test_random_baseline_with_one_relevant_chunk():
    hit1, hit3, reciprocal = run_eval.random_baseline(4, 1)
    assert hit1 == pytest.approx(0.25)
    assert hit3 == pytest.approx(0.75)
    assert reciprocal == pytest.approx((1 + 1 / 2 + 1 / 3 + 1 / 4) / 4)
