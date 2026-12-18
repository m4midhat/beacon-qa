import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beacon_qa.agents.case_parsing import extract_json_array, merge_raw_cases, to_test_cases  # noqa: E402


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

    def test_ignores_a_stray_bracket_in_surrounding_prose(self):
        # A naive "first [ to last ]" scan would grab from the real array's
        # opening bracket all the way to this unrelated bracket in a later
        # sentence, producing an unparseable blob. The bracket-depth scan
        # should still find the real, self-contained array.
        response = (
            '[{"id": "TC-001", "title": "Case one"}]\n\n'
            "Note: see the appendix [1] for background on this flow."
        )
        data = extract_json_array(response)
        self.assertEqual(data, [{"id": "TC-001", "title": "Case one"}])

    def test_recovers_complete_cases_from_an_array_that_never_closed(self):
        # Simulates the model running out of context mid-batch: the array
        # opens but is cut off partway through the second case.
        response = (
            '[{"id": "TC-001", "title": "Case one"}, '
            '{"id": "TC-002", "title": "Case two'
        )
        data = extract_json_array(response)
        self.assertEqual(data, [{"id": "TC-001", "title": "Case one"}])

    def test_ignores_a_nested_string_array_when_the_outer_array_is_broken(self):
        # The outer array is malformed (trailing comma), but a nested
        # "steps" list is valid JSON all on its own — that list of plain
        # strings must not be mistaken for the batch of case objects.
        response = (
            '[{"id": "TC-001", "title": "Case one", "steps": ["Step 1", "Step 2"],}]'
        )
        self.assertEqual(extract_json_array(response), [])

    def test_merge_raw_cases_lets_a_later_turn_replace_by_id(self):
        first_turn = '[{"id": "TC-001", "title": "Draft"}, {"id": "TC-002", "title": "Keep me"}]'
        second_turn = '[{"id": "TC-001", "title": "Fixed per review"}, {"id": "TC-003", "title": "New case"}]'
        merged = merge_raw_cases([first_turn, second_turn])
        self.assertEqual(
            merged,
            [
                {"id": "TC-001", "title": "Fixed per review"},
                {"id": "TC-002", "title": "Keep me"},
                {"id": "TC-003", "title": "New case"},
            ],
        )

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

    def test_to_test_cases_flattens_a_structured_test_data_field(self):
        # Models often hand back test_data as key/value pairs rather than
        # a flat string — every exporter expects a string, so this needs
        # to be readable text, not a dict that crashes on write.
        raw = [{"title": "Login with valid credentials",
                "test_data": {"username": "testuser", "password": "testpassword"}}]
        case = to_test_cases(raw, id_prefix="TC")[0]
        self.assertEqual(case.test_data, "username: testuser, password: testpassword")
        self.assertIsInstance(case.test_data, str)


if __name__ == "__main__":
    unittest.main()
