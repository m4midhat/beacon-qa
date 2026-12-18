import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beacon_qa.state import TestCase, WorkflowState  # noqa: E402


class StateRoundTripTests(unittest.TestCase):
    def test_save_and_load_round_trips_everything(self):
        state = WorkflowState(source_paths=["spec.md"])
        state.requirements_text = "members redeem vouchers"
        state.project_profile.has_web_ui = True
        state.test_cases = [
            TestCase(
                id="TC-001", title="Case", preconditions="logged in",
                steps=["step 1"], expected_result="works",
                tags=["smoke"], severity="High", priority="P1", platform="web",
            )
        ]

        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp)
            state.save(state_dir)
            loaded = WorkflowState.load(state_dir, state.run_id)

        self.assertEqual(loaded.requirements_text, state.requirements_text)
        self.assertTrue(loaded.project_profile.has_web_ui)
        self.assertEqual(len(loaded.test_cases), 1)
        self.assertEqual(loaded.test_cases[0].id, "TC-001")

    def test_latest_run_id_picks_most_recently_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp)
            first = WorkflowState()
            first.save(state_dir)
            second = WorkflowState()
            second.save(state_dir)
            self.assertEqual(WorkflowState.latest_run_id(state_dir), second.run_id)

    def test_all_test_cases_combines_functional_and_ui_ux_sets(self):
        state = WorkflowState()
        state.test_cases = [
            TestCase(
                id="TC-001", title="Functional case", preconditions="", steps=[],
                expected_result="", tags=[], severity="Medium", priority="P2", platform="web",
            )
        ]
        state.ui_ux_cases = [
            TestCase(
                id="UX-001", title="UI case", preconditions="", steps=[],
                expected_result="", tags=["ui_ux"], severity="Low", priority="P3", platform="web",
            )
        ]
        combined = state.all_test_cases()
        self.assertEqual([tc.id for tc in combined], ["TC-001", "UX-001"])


if __name__ == "__main__":
    unittest.main()
