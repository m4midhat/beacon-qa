"""Stage 2 — surfaces ambiguities as a short list of plain questions, then
hands them to whoever is running the pipeline to answer before anything
downstream gets written.
"""

from __future__ import annotations

import re

from ..agent_factory import build_agent
from ..state import ClarifyingQuestion, WorkflowState
from ..usage_tracker import UsageTracker
from .stage_runner import run_single_agent

_LIST_ITEM = re.compile(r"^\s*(?:\d+[.)]|-|\*)\s+(.*\S)\s*$")
_QUESTIONS_READY = "QUESTIONS_READY"
_NO_QUESTIONS = "NO_QUESTIONS"


def _parse_questions(text: str) -> list[str]:
    questions = []
    for line in text.splitlines():
        match = _LIST_ITEM.match(line)
        if match:
            questions.append(match.group(1))
    return questions


async def run(state: WorkflowState, model_client, usage_tracker: UsageTracker) -> bool:
    """Returns True if there are unresolved questions that need an answer
    before the pipeline can move on."""
    agent = build_agent("clarification_specialist", model_client)
    task = (
        "Requirements brief:\n\n"
        f"{state.requirements_text}\n\n"
        "List the real ambiguities a tester would get stuck on."
    )
    response = await run_single_agent(agent, task, usage_tracker)

    if _NO_QUESTIONS in response and _QUESTIONS_READY not in response:
        state.clarifying_questions = []
        return False

    questions = _parse_questions(response)
    state.clarifying_questions = [ClarifyingQuestion(question=q) for q in questions]
    return bool(state.clarifying_questions)


def collect_answers_from_stdin(state: WorkflowState) -> None:
    """Prints each open question and reads the answer from the console.
    This is the one point in the pipeline that's meant to be interactive."""
    unresolved = state.unresolved_questions()
    if not unresolved:
        return
    print("\nA few things need a human call before this can continue:\n")
    for question in unresolved:
        print(f"  Q: {question.question}")
        answer = input("  A: ").strip()
        question.answer = answer or "No preference given — proceeding with the most common default."
        print()
