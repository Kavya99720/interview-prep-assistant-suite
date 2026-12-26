"""Argument extraction in the rule-based fallback."""
import pytest

from app.agent.generation import _rule_based_fallback
from app.agent.parser import parse_step


def extract(question: str) -> tuple:
    decision = parse_step(_rule_based_fallback(f"Question: {question}"))
    return decision["action"], decision["action_input"]


@pytest.mark.parametrize("question, name", [
    ("In Big O, how slow can linear search get?", "linear search"),
    ("Is the runtime of binary tree search always good?", "binary tree search"),
    ("Big O: what do hash maps cost?", "hash map"),
    ("What is the complexity of heap sort?", "heap sort"),
])
def test_only_the_algorithm_name_is_extracted(question, name):
    assert extract(question) == ("complexity_lookup", name)


@pytest.mark.parametrize("question, pairs", [
    ("With 6,2; 10,3 on my marksheet, what CGPA is that?", "6,2;10,3"),
    ("My CGPA inputs are 7.5,4;8,2 please.", "7.5,4;8,2"),
    ("CGPA for 9,4;6 thanks", "9,4;6"),  # incomplete pair is passed on, not dropped
])
def test_only_the_cgpa_pairs_are_extracted(question, pairs):
    assert extract(question) == ("calculate_cgpa", pairs)


@pytest.mark.parametrize("question, numbers", [
    ("The threshold is 6.8 and I have 7.9. Am I eligible?", "7.9,6.8"),
    ("At least 8 is needed, mine is 7.2, eligible?", "7.2,8"),
    ("6 is the cut-off but I hold 8.8, am I eligible?", "8.8,6"),
    ("I hold 8.8, the minimum is 6. Eligible?", "8.8,6"),
    ("Eligibility for 7.1 against a requirement of 6.9", "7.1,6.9"),
    ("Eligibility check: 9.2 then 8.4", "9.2,8.4"),  # no cue: CGPA first
])
def test_eligibility_tells_the_minimum_from_the_cgpa(question, numbers):
    assert extract(question) == ("check_eligibility", numbers)


@pytest.mark.parametrize("question, text", [
    ("How long is my resume: Led a robotics club.", "Led a robotics club."),
    ("Word count for this resume:\nTools: Git\nLed two projects", "Tools: Git Led two projects"),
])
def test_only_the_resume_text_after_the_colon_is_counted(question, text):
    assert extract(question) == ("check_resume_length", text)


def test_colon_inside_resume_text_is_not_a_separator():
    question = "Skills: Go and SQL. Is this resume too long?"
    assert extract(question) == ("check_resume_length", question)


@pytest.mark.parametrize("question, expression", [
    ("Kindly multiply 7 * 6.", "7 * 6"),
    ("Tell me 3 * 2.5.", "3 * 2.5"),
    ("Evaluate 9 / 0.5", "9 / 0.5"),
    ("Solve 11 - 4 . ", "11 - 4"),
])
def test_sentence_punctuation_is_stripped_from_expressions(question, expression):
    assert extract(question) == ("calculator", expression)
