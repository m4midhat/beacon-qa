"""Optional stage — only runs when a Figma file is configured. Adds UI/UX
and accessibility test cases on top of the functional set, written against
an actual description of the design rather than a guess at what it looks
like.
"""

from __future__ import annotations

from pathlib import Path

from ..agent_factory import build_agent, load_best_practices
from ..config import Settings
from ..integrations.figma_client import describe_file
from ..state import WorkflowState
from ..usage_tracker import UsageTracker
from .case_parsing import extract_json_array, to_test_cases
from .stage_runner import run_single_agent


async def run(state: WorkflowState, model_client, settings: Settings, usage_tracker: UsageTracker) -> None:
    if not settings.figma_enabled:
        return

    design_description = describe_file(settings.credentials.figma.get("api_token", ""), settings.figma_file_key)
    house_format = load_best_practices(settings.path("best_practices_dir"), "test_case")

    reviewer = build_agent(
        "ui_reviewer", model_client,
        extra_instructions=f"House format, tags, and scales:\n\n{house_format}",
    )
    task = (
        "Figma screens for this project:\n\n"
        f"{design_description}\n\n"
        "User flows, for context on how these screens connect:\n\n"
        f"{state.user_flows_markdown}\n\n"
        "Write the UI/UX test case set as a JSON array."
    )
    response = await run_single_agent(reviewer, task, usage_tracker)
    raw_cases = extract_json_array(response)
    cases = to_test_cases(raw_cases, id_prefix="UX")
    for case in cases:
        if "ui_ux" not in case.tags:
            case.tags.append("ui_ux")
    state.ui_ux_cases = cases
