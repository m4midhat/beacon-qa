"""Stage 5 — writes the test case set, with a reviewer checking coverage
discipline (negative, boundary, security, etc.) before the batch is final.
"""

from __future__ import annotations

from pathlib import Path

from ..agent_factory import build_agent, load_best_practices
from ..state import WorkflowState
from ..usage_tracker import UsageTracker
from .case_parsing import merge_raw_cases, to_test_cases
from .stage_runner import run_stage_chat

_APPROVAL_PHRASE = "CASES_APPROVED"


def _coverage_instructions(state: WorkflowState) -> str:
    profile = state.project_profile
    required = ["functional", "negative", "boundary", "smoke", "regression"]
    if profile.needs_cross_browser:
        required.append(
            "cross_browser — repeat the key flows across the supported desktop "
            "browsers (Chrome, Firefox, Safari, Edge) and mobile web"
        )
    if profile.needs_cross_device:
        required.append(
            "cross_device — repeat the key flows across iPhone, iPad, Android "
            "phone, and Android tablet, on both the latest and one prior OS version"
        )
    if profile.has_api:
        required.append("api")
    if profile.has_database:
        required.append("database")
    return (
        "Testing types this project needs covered: " + ", ".join(required) + ".\n\n"
        "If the reviewer asks for additions or fixes, respond with only the "
        "new or corrected cases — not the whole batch again. Give every case "
        "a stable `id`, and if you're correcting one you already wrote, reuse "
        "its exact id so it's recognized as a replacement rather than a "
        "duplicate; a brand new case gets a new id that doesn't collide with "
        "an earlier one."
    )


async def run(state: WorkflowState, model_client, best_practices_dir: Path, usage_tracker: UsageTracker) -> None:
    house_format = load_best_practices(best_practices_dir, "test_case")
    writer = build_agent(
        "test_case_writer", model_client,
        extra_instructions=f"House format, tags, and scales:\n\n{house_format}\n\n{_coverage_instructions(state)}",
    )
    reviewer = build_agent(
        "case_reviewer", model_client,
        extra_instructions=f"House coverage checklist:\n\n{house_format}",
    )

    task = (
        "Test plan:\n\n"
        f"{state.test_plan_markdown}\n\n"
        "User flows:\n\n"
        f"{state.user_flows_markdown}\n\n"
        "Write the test case set as a JSON array."
    )

    result = await run_stage_chat(
        [writer, reviewer], task, _APPROVAL_PHRASE, usage_tracker, max_messages=10,
    )
    raw_cases = merge_raw_cases(result.all_from("test_case_writer"))
    state.test_cases = to_test_cases(raw_cases, id_prefix="TC")
