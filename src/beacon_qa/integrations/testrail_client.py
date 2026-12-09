"""Thin wrapper over the TestRail v2 REST API — just the few calls the
uploader needs: find or create a section, then add cases under it.

TestRail instances vary in which custom fields they've set up, so this
keeps to the fields present in TestRail's default case template
(preconditions, steps, expected result, priority) and sends anything from
`extra_custom_fields` as-is. If your instance uses different custom field
names for severity or tags, set `custom_field_map` in settings.yaml to
match — see config/settings.yaml for where that lives.
"""

from __future__ import annotations

import requests

_PRIORITY_TO_TESTRAIL = {"P0": 4, "P1": 3, "P2": 2, "P3": 1}  # TestRail's default scale, high to low


class TestRailConfigError(RuntimeError):
    pass


class TestRailClient:
    def __init__(self, base_url: str, email: str, api_key: str):
        if not (base_url and email and api_key):
            raise TestRailConfigError("TestRail credentials are incomplete")
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.auth = (email, api_key)
        self.session.headers.update({"Content-Type": "application/json"})

    def _post(self, endpoint: str, payload: dict) -> dict:
        response = self.session.post(f"{self.base_url}/index.php?/api/v2/{endpoint}", json=payload)
        response.raise_for_status()
        return response.json()

    def _get(self, endpoint: str) -> dict:
        response = self.session.get(f"{self.base_url}/index.php?/api/v2/{endpoint}")
        response.raise_for_status()
        return response.json()

    def get_or_create_section(self, project_id: str, suite_id: str, name: str) -> int:
        existing = self._get(f"get_sections/{project_id}&suite_id={suite_id}")
        for section in existing.get("sections", existing if isinstance(existing, list) else []):
            if section.get("name") == name:
                return section["id"]
        created = self._post(
            f"add_section/{project_id}",
            {"name": name, "suite_id": suite_id},
        )
        return created["id"]

    def add_case(self, section_id: int, case_payload: dict) -> dict:
        return self._post(f"add_case/{section_id}", case_payload)


def build_case_payload(case, custom_field_map: dict[str, str] | None = None) -> dict:
    custom_field_map = custom_field_map or {}
    payload = {
        "title": case.title,
        "custom_preconds": case.preconditions,
        "custom_steps": "\n".join(f"{i}. {s}" for i, s in enumerate(case.steps, start=1)),
        "custom_expected": case.expected_result,
        "priority_id": _PRIORITY_TO_TESTRAIL.get(case.priority, 2),
    }
    if "severity" in custom_field_map:
        payload[custom_field_map["severity"]] = case.severity
    if "tags" in custom_field_map:
        payload[custom_field_map["tags"]] = ", ".join(case.tags)
    if "platform" in custom_field_map:
        payload[custom_field_map["platform"]] = case.platform
    return payload
