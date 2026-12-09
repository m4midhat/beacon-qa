import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beacon_qa.agents.case_parsing import extract_json_array, to_test_cases  # noqa: E402


class CaseParsingTests(unittest.TestCase):
    def test_extracts_array_wrapped_in_prose_and_code_fence(self):
        response = (
            "Here you go:\n```json\n"
            '[{"id": "TC-001", "title": "Case one"}]\n'
            "```\nLet me know if you need more."
        )
        data = extract_json_array(response)
        self.assertEqual(data, [{"id": "TC-001", "title": "Case one"}])

    def test_returns_empty_list_on_garbage(self):
        self.assertEqual(extract_json_array("not json at all"), [])

    def test_returns_empty_list_on_malformed_array(self):
        self.assertEqual(extract_json_array("[{\"id\": \"TC-001\", title missing quotes}]"), [])

    def test_to_test_cases_fills_missing_id_and_normalizes_scales(self):
        raw = [
            {
                "title": "No id given",
                "steps": "Step one\nStep two",
                "tags": "Negative, Boundary",
                "severity": "whatever",
                "priority": "nonsense",
            }
        ]
        cases = to_test_cases(raw, id_prefix="TC", start_index=5)
        case = cases[0]
        self.assertEqual(case.id, "TC-005")
        self.assertEqual(case.steps, ["Step one", "Step two"])
        self.assertEqual(case.tags, ["negative", "boundary"])
        self.assertEqual(case.severity, "Medium")  # invalid input falls back to the safe default
        self.assertEqual(case.priority, "P2")

    def test_to_test_cases_preserves_valid_scales(self):
        raw = [{"title": "x", "severity": "Critical", "priority": "p0"}]
        case = to_test_cases(raw, id_prefix="TC")[0]
        self.assertEqual(case.severity, "Critical")
        self.assertEqual(case.priority, "P0")


if __name__ == "__main__":
    unittest.main()
