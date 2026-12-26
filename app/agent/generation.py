import logging
import os
import re

from app.agent.complexities import COMPLEXITIES
from app.shared import settings

logger = logging.getLogger(__name__)

LLM_MODE = "llm"
FALLBACK_MODE = "rule_based_fallback"

_NUMBER = r"\d+(?:\.\d+)?"
_NOTES_CUE = re.compile(r"\b(?:notes?|uploaded|(?:my|the) (?:documents?|files?))\b", re.IGNORECASE)
_MINIMUM_CUE = re.compile(
    r"\b(?:min(?:imum)?|cut[- ]?off|required|requirement|requires|threshold|at least|needed|criteri(?:on|a))\b",
    re.IGNORECASE,
)

SYSTEM_PROMPT_TEMPLATE = """You are a placement and interview-prep assistant agent.
Investigate the user's question using the available tools before answering.

Available tools:
- calculator: evaluates a math expression, e.g. "340 * 12"
- lookup: looks up a known fact, e.g. "Berlin population"
- calculate_cgpa: input "grade_point,credits;grade_point,credits" pairs
- check_eligibility: input "cgpa,min_required" - checks if cgpa meets a threshold
- check_resume_length: input the resume text - flags length against a one-page guideline
- complexity_lookup: input an algorithm/data-structure name, e.g. "binary search"
- search_notes: input a question or keywords - searches the loaded interview prep notes (through the MCP server) and returns passages with ids

For a tool call, respond exactly as:
Thought: <brief reason for the next action>
Action: <tool name>
Action Input: <single tool argument>

After receiving an Observation, either call another tool or finish with:
Thought: <brief conclusion>
Final Answer: <grounded answer>

If a tool call was blocked and you see "Blocked: <reason>" as an
observation, do not retry the same blocked action — explain the
situation in your Final Answer instead.

Do not invent tool results. Only use what an Observation actually gave you.
"""


def generate_step(scratchpad: str) -> tuple[str, str]:
    """Returns (reply, mode) where mode is "llm" or "rule_based_fallback"."""
    api_key = os.getenv("GROQ_API_KEY")
    if api_key:
        try:
            result = _generate_with_groq(scratchpad, api_key)
            if result.strip():
                return result, LLM_MODE
            logger.warning("LLM returned an empty response; using rule-based fallback")
        except Exception as e:
            # Only the type is logged: messages can echo request data or credentials.
            logger.warning("LLM call failed (%s); using rule-based fallback", type(e).__name__)
    return _rule_based_fallback(scratchpad), FALLBACK_MODE


def _generate_with_groq(scratchpad: str, api_key: str) -> str:
    from groq import Groq

    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    client = Groq(api_key=api_key, timeout=settings.LLM_TIMEOUT_SECONDS, max_retries=settings.LLM_MAX_RETRIES)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT_TEMPLATE},
            {"role": "user", "content": scratchpad},
        ],
        temperature=0.1,
        max_tokens=1024,
        reasoning_effort="low",
    )
    content = response.choices[0].message.content
    return content.strip() if content else ""


def _algorithm_name(q: str) -> str:
    """A known algorithm name found anywhere in the question, else the text after of/for."""
    found = []
    for name in COMPLEXITIES:
        match = re.search(rf"\b({re.escape(name)})s?\b", q)
        if match:
            found.append((match.start(), -len(name), name))
    if found:
        return min(found)[2]  # earliest mention; the longer name on a tie
    match = re.search(r"(?:of|for)\s+([a-z ]+?)(?:\?|$)", q)
    return match.group(1).strip() if match else q


def _cgpa_pairs(question: str) -> str:
    """The "grade,credits;grade,credits" run, without the words around it."""
    for match in re.finditer(rf"{_NUMBER}(?:\s*[,;]\s*{_NUMBER})+", question):
        if ";" in match.group():
            # Kept whole, so an incomplete pair is reported by the tool, not dropped.
            return re.sub(r"\s+", "", match.group())
    return question


def _eligibility_numbers(question: str) -> tuple[str, str] | None:
    """(cgpa, minimum) from the first two numbers, using cue words to tell them apart."""
    numbers = list(re.finditer(_NUMBER, question))[:2]
    if len(numbers) < 2:
        return None
    breaks = list(re.finditer(r"[,;?!]|\.(?!\d)|\b(?:and|but|while)\b", question, re.IGNORECASE))

    before, after = [], []
    for i, number in enumerate(numbers):
        # Words on each side, limited to this clause and not crossing the other number.
        left = max([b.end() for b in breaks if b.end() <= number.start()]
                   + [n.end() for n in numbers[:i]] + [0])
        right = min([b.start() for b in breaks if b.start() >= number.end()]
                    + [n.start() for n in numbers[i + 1:]] + [len(question)])
        before.append(question[left:number.start()])
        after.append(question[number.end():right])

    first, second = (n.group() for n in numbers)
    for side in (before, after):
        is_minimum = [bool(_MINIMUM_CUE.search(text)) for text in side]
        if is_minimum[0] != is_minimum[1]:
            return (second, first) if is_minimum[0] else (first, second)
    return first, second  # no cue either way: assume the CGPA comes first


def _resume_text(question: str) -> str:
    """The text after "...resume...:" if there is one, else the whole question."""
    lead, colon, rest = question.partition(":")
    if colon and "resume" in lead.lower() and rest.strip():
        question = rest
    # The parser reads one line per field; joining keeps the word count.
    return " ".join(question.split())


def _rule_based_fallback(scratchpad: str) -> str:
    if "Blocked:" in scratchpad:
        blocked_reason = scratchpad.rsplit("Blocked:", 1)[1].strip()
        return f"Thought: That action was blocked.\nFinal Answer: I could not complete this because: {blocked_reason}"

    if "Observation:" in scratchpad:
        obs = scratchpad.rsplit("Observation:", 1)[1].strip()
        return f"Thought: I have the result.\nFinal Answer: {obs}"

    question = scratchpad.split("Question:", 1)[-1].strip()
    q = question.lower()

    if any(kw in q for kw in ["complexity", "big o", "time complexity", "worst case", "best case", "average case", "runtime"]):
        arg = _algorithm_name(q)
        return f"Thought: I need to look up algorithm complexity.\nAction: complexity_lookup\nAction Input: {arg}"
    if "resume" in q and ("length" in q or "word" in q or "long" in q or "one page" in q):
        return f"Thought: I need to check resume length.\nAction: check_resume_length\nAction Input: {_resume_text(question)}"
    if "cgpa" in q and ";" in question:
        return f"Thought: I need to calculate CGPA.\nAction: calculate_cgpa\nAction Input: {_cgpa_pairs(question)}"
    if "eligib" in q:
        numbers = _eligibility_numbers(question)
        if numbers:
            arg = f"{numbers[0]},{numbers[1]}"
            return f"Thought: I need to check eligibility.\nAction: check_eligibility\nAction Input: {arg}"
        return "Thought: I don't have enough information.\nFinal Answer: I need both your CGPA and the minimum required CGPA to check eligibility."
    if _NOTES_CUE.search(question):
        return f"Thought: I should search the loaded notes.\nAction: search_notes\nAction Input: {' '.join(question.split())}"
    if any(op in question for op in ["+", "-", "*", "/"]):
        match = re.search(r"[-+*/0-9. ]{3,}", question)
        # A final period ends the sentence; a decimal point always has a digit after it.
        arg = re.sub(r"[.\s]+$", "", match.group()).strip() if match else question
        return f"Thought: I need to calculate.\nAction: calculator\nAction Input: {arg}"

    return "Thought: I can answer directly.\nFinal Answer: I don't have a tool for this question."
