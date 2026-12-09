import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beacon_qa.exporters import csv_exporter, excel_exporter, md_exporter  # noqa: E402
from beacon_qa.state import TestCase, WorkflowState  # noqa: E402

_CASES = [
    TestCase(
        id="TC-001", title="Redeem with sufficient balance", preconditions="logged in",
        steps=["Open page", "Tap redeem"], expected_result="Code issued",
        tags=["functional", "smoke"], severity="High", priority="P1", platform="web",
        linked_flow="Redeem a voucher",
    ),
]


class ExporterTests(unittest.TestCase):
    def test_excel_export_writes_header_and_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = excel_exporter.export(_CASES, Path(tmp) / "cases.xlsx")
            import openpyxl

            sheet = openpyxl.load_workbook(path).active
            self.assertEqual(sheet.cell(row=1, column=1).value, "ID")
            self.assertEqual(sheet.cell(row=2, column=1).value, "TC-001")

    def test_csv_export_round_trips_steps(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = csv_exporter.export(_CASES, Path(tmp) / "cases.csv")
            with path.open(encoding="utf-8") as handle:
                rows = list(csv.reader(handle))
            self.assertEqual(rows[0][0], "ID")
            self.assertIn("Open page", rows[1][3])

    def test_markdown_export_writes_three_files(self):
        state = WorkflowState()
        state.user_flows_markdown = "# Flow"
        state.test_plan_markdown = "# Plan"
        state.test_cases = _CASES

        with tempfile.TemporaryDirectory() as tmp:
            written = md_exporter.export(state, Path(tmp))
            names = {p.name for p in written}
            self.assertEqual(names, {"user_flows.md", "test_plan.md", "test_cases.md"})
            cases_text = (Path(tmp) / "test_cases.md").read_text(encoding="utf-8")
            self.assertIn("TC-001", cases_text)


if __name__ == "__main__":
    unittest.main()
