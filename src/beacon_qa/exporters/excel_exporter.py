"""Writes the test case set to an .xlsx workbook, one row per case, with a
header row frozen and column widths that don't need manual resizing."""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from ..state import TestCase

_COLUMNS = [
    ("ID", "id"),
    ("Title", "title"),
    ("Preconditions", "preconditions"),
    ("Steps", "steps"),
    ("Test Data", "test_data"),
    ("Expected Result", "expected_result"),
    ("Tags", "tags"),
    ("Severity", "severity"),
    ("Priority", "priority"),
    ("Platform", "platform"),
    ("Linked Flow", "linked_flow"),
]


def _cell_value(case: TestCase, attr: str) -> str:
    value = getattr(case, attr)
    if isinstance(value, list):
        if attr == "steps":
            return "\n".join(f"{i}. {s}" for i, s in enumerate(value, start=1))
        return ", ".join(value)
    return value


def export(cases: list[TestCase], output_path: Path) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Test Cases"

    for col_index, (header, _) in enumerate(_COLUMNS, start=1):
        cell = sheet.cell(row=1, column=col_index, value=header)
        cell.font = Font(bold=True)
    sheet.freeze_panes = "A2"

    for row_index, case in enumerate(cases, start=2):
        for col_index, (_, attr) in enumerate(_COLUMNS, start=1):
            cell = sheet.cell(row=row_index, column=col_index, value=_cell_value(case, attr))
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    widths = [10, 32, 24, 40, 20, 32, 18, 12, 10, 14, 20]
    for col_index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(col_index)].width = width

    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output_path)
    return output_path
