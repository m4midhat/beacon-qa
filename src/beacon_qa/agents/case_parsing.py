"""Turns a model's JSON-array response into TestCase records.

Local models don't reliably stick to "respond with only JSON" — there's
often a stray code fence or a sentence before/after. This pulls out the
first well-formed JSON array it can find rather than trusting the whole
response to be clean.
"""

from __future__ import annotations

import json
import re

from ..state import TestCase

_ARRAY_PATTERN = re.compile(r"\[.*\]", re.DOTALL)

_VALID_SEVERITIES = {"critical", "high", "medium", "low"}
_VALID_PRIORITIES = {"p0", "p1", "p2", "p3"}


def extract_json_array(text: str) -> list[dict]:
    match = _ARRAY_PATTERN.search(text)
    if not match:
        return []
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _normalize_severity(value: str) -> str:
    cleaned = (value or "").strip().lower()
    return cleaned.capitalize() if cleaned in _VALID_SEVERITIES else "Medium"


def _normalize_priority(value: str) -> str:
    cleaned = (value or "").strip().lower()
    return cleaned.upper() if cleaned in _VALID_PRIORITIES else "P2"


def to_test_cases(raw_cases: list[dict], id_prefix: str, start_index: int = 1) -> list[TestCase]:
    cases: list[TestCase] = []
    for offset, raw in enumerate(raw_cases, start=start_index):
        steps = raw.get("steps") or []
        if isinstance(steps, str):
            steps = [s.strip() for s in steps.split("\n") if s.strip()]
        tags = raw.get("tags") or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]

        cases.append(
            TestCase(
                id=raw.get("id") or f"{id_prefix}-{offset:03d}",
                title=raw.get("title", "Untitled test case"),
                preconditions=raw.get("preconditions", ""),
                steps=steps,
                expected_result=raw.get("expected_result", ""),
                tags=[t.lower().replace(" ", "_") for t in tags],
                severity=_normalize_severity(raw.get("severity", "")),
                priority=_normalize_priority(raw.get("priority", "")),
                platform=raw.get("platform", ""),
                test_data=raw.get("test_data", ""),
                linked_flow=raw.get("linked_flow", ""),
            )
        )
    return cases
