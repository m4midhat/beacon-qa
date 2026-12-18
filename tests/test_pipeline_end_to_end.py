"""Runs the whole pipeline against a scripted model client — no Ollama
server required — to prove the stages wire together correctly: the
termination phrases actually stop each round robin, state advances through
every stage, and the exporters get real content to write.
"""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from autogen_ext.models.replay import ReplayChatCompletionClient  # noqa: E402

from beacon_qa import workflow  # noqa: E402
from beacon_qa.config import load_settings  # noqa: E402

_SAMPLE_REQUIREMENTS = Path(__file__).resolve().parents[1] / "examples" / "sample_requirements.md"

_SCRIPTED_RESPONSES = [
    "Members redeem loyalty vouchers from their account page; balance is "
    "deducted and a redemption code is issued, usable on web and mobile.\n"
    "PROFILE: web=yes mobile=yes api=yes database=yes",
    "1. Member opens account page\n2. Member taps Redeem\n3. System deducts points",
    "FLOW_APPROVED",
    "# Test Plan\nIn scope: redemption flow.",
    "PLAN_APPROVED",
    '[{"id": "TC-001", "title": "Redeem with sufficient balance", '
    '"preconditions": "logged in", "steps": ["Open page", "Tap redeem"], '
    '"test_data": "balance=500", "expected_result": "Code issued", '
    '"tags": ["functional", "smoke"], "severity": "High", "priority": "P1", '
    '"platform": "web", "linked_flow": "Redeem a voucher"}]',
    "CASES_APPROVED",
]


class PipelineEndToEndTests(unittest.IsolatedAsyncioTestCase):
    async def test_full_run_reaches_done_with_exports(self):
        settings = load_settings()
        with tempfile.TemporaryDirectory(prefix="beacon_qa_test_") as tmp:
            tmp_dir = Path(tmp)
            settings.raw["paths"]["output_dir"] = str(tmp_dir / "output")
            settings.raw["paths"]["state_dir"] = str(tmp_dir / "state")
            settings.raw["paths"]["log_dir"] = str(tmp_dir / "logs")

            replay_client = ReplayChatCompletionClient(list(_SCRIPTED_RESPONSES))
            with patch("beacon_qa.workflow.build_model_client", return_value=replay_client):
                state = await workflow.run_pipeline([str(_SAMPLE_REQUIREMENTS)], settings)

            self.assertEqual(state.stage, "done")
            self.assertTrue(state.project_profile.has_web_ui)
            self.assertTrue(state.project_profile.has_database)
            self.assertIn("Member", state.user_flows_markdown)
            self.assertIn("Test Plan", state.test_plan_markdown)
            self.assertEqual(len(state.test_cases), 1)
            self.assertEqual(state.test_cases[0].id, "TC-001")
            self.assertEqual(len(state.exported_files), 5)  # xlsx, csv, 3 md files
            for exported in state.exported_files:
                self.assertTrue(Path(exported).exists())

    async def test_resume_skips_finished_stages(self):
        settings = load_settings()
        with tempfile.TemporaryDirectory(prefix="beacon_qa_test_resume_") as tmp:
            tmp_dir = Path(tmp)
            settings.raw["paths"]["output_dir"] = str(tmp_dir / "output")
            settings.raw["paths"]["state_dir"] = str(tmp_dir / "state")
            settings.raw["paths"]["log_dir"] = str(tmp_dir / "logs")

            replay_client = ReplayChatCompletionClient(list(_SCRIPTED_RESPONSES))
            with patch("beacon_qa.workflow.build_model_client", return_value=replay_client):
                state = await workflow.run_pipeline([str(_SAMPLE_REQUIREMENTS)], settings)
            run_id = state.run_id

            # Resuming an already-finished run should not call the model again —
            # hand it a client with nothing scripted, so any stage that tries
            # to speak raises instead of silently succeeding.
            empty_client = ReplayChatCompletionClient([])
            with patch("beacon_qa.workflow.build_model_client", return_value=empty_client):
                resumed = await workflow.run_pipeline([], settings, resume_run_id=run_id)

            self.assertEqual(resumed.stage, "done")

    async def test_crash_after_test_cases_still_leaves_files_on_disk(self):
        """The test plan and test cases are flushed to disk right after
        each is produced, not batched up for the final export stage — so a
        crash partway through a later stage shouldn't lose earlier work."""
        settings = load_settings()
        with tempfile.TemporaryDirectory(prefix="beacon_qa_test_crash_") as tmp:
            tmp_dir = Path(tmp)
            settings.raw["paths"]["output_dir"] = str(tmp_dir / "output")
            settings.raw["paths"]["state_dir"] = str(tmp_dir / "state")
            settings.raw["paths"]["log_dir"] = str(tmp_dir / "logs")

            # Only enough responses to get through test_cases — the run
            # should never reach a point where it needs more than this.
            responses_through_test_cases = _SCRIPTED_RESPONSES[:7]
            replay_client = ReplayChatCompletionClient(list(responses_through_test_cases))
            crash = AsyncMock(side_effect=RuntimeError("simulated crash entering ui_ux_cases"))

            with patch("beacon_qa.workflow.build_model_client", return_value=replay_client), \
                 patch("beacon_qa.workflow.figma_ui_agent.run", new=crash):
                with self.assertRaises(RuntimeError):
                    await workflow.run_pipeline([str(_SAMPLE_REQUIREMENTS)], settings)

            state_dir = tmp_dir / "state"
            saved_runs = list(state_dir.glob("*.json"))
            self.assertEqual(len(saved_runs), 1)
            run_id = saved_runs[0].stem

            output_dir = tmp_dir / "output" / run_id
            self.assertIn("TC-001", (output_dir / "test_cases.md").read_text(encoding="utf-8"))
            self.assertIn("Test Plan", (output_dir / "test_plan.md").read_text(encoding="utf-8"))
            self.assertIn("Member", (output_dir / "user_flows.md").read_text(encoding="utf-8"))
            self.assertTrue((output_dir / "test_cases.xlsx").exists())
            self.assertTrue((output_dir / "test_cases.csv").exists())


if __name__ == "__main__":
    unittest.main()
