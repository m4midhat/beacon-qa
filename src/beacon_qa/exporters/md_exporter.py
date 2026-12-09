"""Writes the user flows, test plan, and test case set out as Markdown —
the format that's easiest to drop straight into a wiki page or a PR."""

from __future__ import annotations

from pathlib import Path

from ..state import TestCase, WorkflowState


def _case_table(cases: list[TestCase]) -> str:
    if not cases:
        return "_No cases in this set._\n"
    header = (
        "| ID | Title | Tags | Severity | Priority | Platform | Steps | Expected Result |\n"
        "|---|---|---|---|---|---|---|---|\n"
    )
    rows = []
    for case in cases:
        steps = "<br>".join(f"{i}. {s}" for i, s in enumerate(case.steps, start=1))
        rows.append(
            f"| {case.id} | {case.title} | {', '.join(case.tags)} | {case.severity} | "
            f"{case.priority} | {case.platform} | {steps} | {case.expected_result} |"
        )
    return header + "\n".join(rows) + "\n"


def export(state: WorkflowState, output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    flows_path = output_dir / "user_flows.md"
    flows_path.write_text(state.user_flows_markdown or "_Not generated._\n", encoding="utf-8")
    written.append(flows_path)

    plan_path = output_dir / "test_plan.md"
    plan_path.write_text(state.test_plan_markdown or "_Not generated._\n", encoding="utf-8")
    written.append(plan_path)

    cases_path = output_dir / "test_cases.md"
    sections = ["# Test Cases\n", "## Functional and coverage cases\n", _case_table(state.test_cases)]
    if state.ui_ux_cases:
        sections += ["\n## UI/UX cases\n", _case_table(state.ui_ux_cases)]
    cases_path.write_text("\n".join(sections), encoding="utf-8")
    written.append(cases_path)

    return written
