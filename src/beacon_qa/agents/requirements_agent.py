"""Stage 1 — turns the raw intake text into an organized requirements brief
and works out what kind of project this is (web/mobile/api/database), which
decides what coverage the later stages need to plan for.
"""

from __future__ import annotations

import re

from ..agent_factory import build_agent
from ..state import ProjectProfile, WorkflowState
from ..usage_tracker import UsageTracker
from .stage_runner import run_single_agent

_PROFILE_LINE = re.compile(
    r"PROFILE:\s*web=(yes|no)\s+mobile=(yes|no)\s+api=(yes|no)\s+database=(yes|no)",
    re.IGNORECASE,
)

_PROFILE_INSTRUCTIONS = """
After the brief, finish with one exact line in this format so the rest of
the team can parse it without re-reading your prose:

PROFILE: web=<yes/no> mobile=<yes/no> api=<yes/no> database=<yes/no>

web = there's a browser-based front end. mobile = there's a native or
hybrid mobile app. api = the feature is or calls a service API, directly or
through a UI. database = the feature reads or writes persisted data. More
than one can be yes.
"""


def _parse_profile(text: str) -> ProjectProfile:
    match = _PROFILE_LINE.search(text)
    if not match:
        # Default to the safest assumption — treat as a web+API project so
        # coverage isn't silently dropped just because parsing failed.
        return ProjectProfile(has_web_ui=True, has_api=True, notes="profile line not found; defaulted")
    web, mobile, api, database = (g.lower() == "yes" for g in match.groups())
    return ProjectProfile(has_web_ui=web, has_mobile_app=mobile, has_api=api, has_database=database)


async def run(state: WorkflowState, model_client, usage_tracker: UsageTracker) -> None:
    agent = build_agent("requirements_analyst", model_client, extra_instructions=_PROFILE_INSTRUCTIONS)
    task = (
        "Here is the raw material collected for this project:\n\n"
        f"{state.requirements_text}\n\n"
        "Write the organized requirements brief."
    )
    brief = await run_single_agent(agent, task, usage_tracker)
    state.project_profile = _parse_profile(brief)
    state.requirements_text = _PROFILE_LINE.sub("", brief).strip()
