"""Pushes the finished test case set into TestRail, grouped into sections
by the user flow each case is linked to (cases with no linked flow land in
a single "General" section)."""

from __future__ import annotations

from collections import defaultdict

from ..config import Settings
from ..integrations.testrail_client import TestRailClient, build_case_payload
from ..logging_setup import get_logger
from ..state import TestCase

logger = get_logger("testrail_uploader")


def upload(cases: list[TestCase], settings: Settings) -> int:
    creds = settings.credentials.testrail
    client = TestRailClient(
        base_url=creds.get("base_url", ""),
        email=creds.get("email", ""),
        api_key=creds.get("api_key", ""),
    )
    project_id = creds.get("project_id", "")
    suite_id = creds.get("suite_id", "")
    custom_field_map = settings.raw.get("testrail", {}).get("custom_field_map", {})

    grouped: dict[str, list[TestCase]] = defaultdict(list)
    for case in cases:
        grouped[case.linked_flow or "General"].append(case)

    uploaded = 0
    for flow_name, flow_cases in grouped.items():
        section_id = client.get_or_create_section(project_id, suite_id, flow_name)
        for case in flow_cases:
            payload = build_case_payload(case, custom_field_map)
            client.add_case(section_id, payload)
            uploaded += 1
        logger.info("uploaded %d case(s) to TestRail section '%s'", len(flow_cases), flow_name)

    return uploaded
