"""Checks the eval set and the run rules. Computes no pass rates."""
import pytest

from app.agent.policies import POLICIES
from eval.agent import run_eval


def test_split_sizes_and_known_tools():
    for split in ("dev", "heldout"):
        questions = run_eval.load_questions(split)
        assert len(questions) == 10
        for question in questions:
            assert all(c["action"] in POLICIES for c in question["expected_calls"]), question["id"]


def test_heldout_needs_confirmation():
    with pytest.raises(SystemExit):
        run_eval.main(["--split", "heldout"])


def test_heldout_refuses_a_second_run(tmp_path, monkeypatch):
    monkeypatch.setattr(run_eval, "RESULTS_DIR", tmp_path)
    (tmp_path / "heldout.md").write_text("earlier results", encoding="utf-8")
    with pytest.raises(SystemExit):
        run_eval.main(["--split", "heldout", "--confirm-final"])
