"""Stage 4 — writes the test plan, with a reviewer checking scope, exit
criteria, and testing-type coverage against the house standard.
"""

from __future__ import annotations

from pathlib import Path

from ..agent_factory import build_agent, load_best_practices
from ..state import WorkflowState
from ..usage_tracker import UsageTracker
from .stage_runner import run_stage_chat

_APPROVAL_PHRASE = "PLAN_APPROVED"


def _profile_summary(state: WorkflowState) -> str:
    profile = state.project_profile
    flags = {
        "web front end": profile.has_web_ui,
        "mobile app": profile.has_mobile_app,
        "API": profile.has_api,
        "database": profile.has_database,
    }
    present = ", ".join(name for name, on in flags.items() if on) or "none detected"
    browser_note = (
        "Cross-browser testing applies — cover Chrome, Firefox, Safari, and Edge on desktop, "
        "plus mobile web." if profile.needs_cross_browser else "Cross-browser testing does not apply."
    )
    device_note = (
        "Cross-device testing applies — cover iPhone, iPad, Android phone, and Android tablet, "
        "across the latest and one prior OS version." if profile.needs_cross_device
        else "Cross-device testing does not apply."
    )
    return f"Project touches: {present}. {browser_note} {device_note}"


async def run(state: WorkflowState, model_client, best_practices_dir: Path, usage_tracker: UsageTracker) -> None:
    house_format = load_best_practices(best_practices_dir, "test_plan")
    author = build_agent(
        "test_plan_author", model_client,
        extra_instructions=(
            f"House format and checklist to follow:\n\n{house_format}\n\n"
            "If the reviewer asks for changes, reply with the complete, "
            "revised plan — not just the parts that changed."
        ),
    )
    reviewer = build_agent(
        "plan_reviewer", model_client,
        extra_instructions=f"House format and checklist to check against:\n\n{house_format}",
    )

    task = (
        "Requirements brief:\n\n"
        f"{state.requirements_text}\n\n"
        f"{_profile_summary(state)}\n\n"
        "User flows:\n\n"
        f"{state.user_flows_markdown}\n\n"
        "Write the test plan."
    )

    result = await run_stage_chat(
        [author, reviewer], task, _APPROVAL_PHRASE, usage_tracker, max_messages=8,
    )
    state.test_plan_markdown = result.last_from("test_plan_author")
