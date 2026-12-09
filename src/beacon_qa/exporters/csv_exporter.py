"""Writes the test case set to a CSV — same columns as the Excel export, for
tools that would rather import a flat file."""

from __future__ import annotations

import csv
from pathlib import Path

from ..state import TestCase

_HEADERS = [
    "ID", "Title", "Preconditions", "Steps", "Test Data",
    "Expected Result", "Tags", "Severity", "Priority", "Platform", "Linked Flow",
]


def export(cases: list[TestCase], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(_HEADERS)
        for case in cases:
            writer.writerow([
                case.id,
                case.title,
                case.preconditions,
                " | ".join(case.steps),
                case.test_data,
                case.expected_result,
                ", ".join(case.tags),
                case.severity,
                case.priority,
                case.platform,
                case.linked_flow,
            ])
    return output_path
