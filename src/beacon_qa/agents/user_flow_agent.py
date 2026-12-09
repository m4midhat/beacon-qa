"""Stage 3 — writes the user flows, with a reviewer checking the draft
against the house format before the pipeline moves on to the test plan.
"""

from __future__ import annotations

from pathlib import Path

from ..agent_factory import build_agent, load_best_practices
from ..state import WorkflowState
from ..usage_tracker import UsageTracker
from .stage_runner import run_stage_chat

_APPROVAL_PHRASE = "FLOW_APPROVED"


def _answered_questions_block(state: WorkflowState) -> str:
    if not state.clarifying_questions:
        return "No open questions were raised."
    lines = [f"- {q.question}\n  Answer: {q.answer}" for q in state.clarifying_questions]
    return "\n".join(lines)


async def run(state: WorkflowState, model_client, best_practices_dir: Path, usage_tracker: UsageTracker) -> None:
    house_format = load_best_practices(best_practices_dir, "user_flow")
    writer = build_agent(
        "user_flow_writer", model_client,
        extra_instructions=(
            f"House format to follow:\n\n{house_format}\n\n"
            "If the reviewer asks for changes, reply with the complete, "
            "revised document — not just the parts that changed."
        ),
    )
    reviewer = build_agent(
        "flow_reviewer", model_client,
        extra_instructions=f"House format to check against:\n\n{house_format}",
    )

    task = (
        "Requirements brief:\n\n"
        f"{state.requirements_text}\n\n"
        "Answers to earlier clarifying questions:\n\n"
        f"{_answered_questions_block(state)}\n\n"
        "Write the user flows."
    )

    result = await run_stage_chat(
        [writer, reviewer], task, _APPROVAL_PHRASE, usage_tracker, max_messages=8,
    )
    state.user_flows_markdown = result.last_from("user_flow_writer")
