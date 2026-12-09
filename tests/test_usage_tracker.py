import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from beacon_qa.usage_tracker import BudgetExceeded, UsageTracker  # noqa: E402


class UsageTrackerTests(unittest.TestCase):
    def test_records_accumulate(self):
        tracker = UsageTracker(context_window_tokens=1000, max_usage_percent=80, warn_at_percent=65)
        tracker.record(100, 50)
        tracker.record(200, 50)
        self.assertEqual(tracker.total_tokens, 400)
        self.assertAlmostEqual(tracker.usage_percent, 40.0)

    def test_check_raises_once_budget_crossed(self):
        tracker = UsageTracker(context_window_tokens=1000, max_usage_percent=80, warn_at_percent=65)
        tracker.record(700, 150)  # 85%
        self.assertTrue(tracker.is_over_budget())
        with self.assertRaises(BudgetExceeded):
            tracker.check()

    def test_check_passes_under_budget(self):
        tracker = UsageTracker(context_window_tokens=1000, max_usage_percent=80, warn_at_percent=65)
        tracker.record(100, 100)
        tracker.check()  # should not raise


if __name__ == "__main__":
    unittest.main()
