import re
import unittest
from pathlib import Path


class DailyScheduleTests(unittest.TestCase):
    def test_three_daily_slots_match_nigeria_delivery_targets(self):
        workflow = Path(".github/workflows/daily.yml").read_text(encoding="utf-8")
        cron_entries = re.findall(r"^\s+- cron: '([^']+)'$", workflow, re.MULTILINE)

        self.assertEqual(
            cron_entries,
            ["0 8 * * *", "0 14 * * *", "0 19 * * *"],
        )
        self.assertIn("09:00, 15:00 and 20:00", workflow)
        self.assertIn("WAT", workflow)
        self.assertIn("Video generation remains separately gated", workflow)
        self.assertNotIn("visual_check", workflow)
        self.assertNotIn("PIXABAY_API_KEY", workflow)

    def test_topic_research_is_written_for_stickman_explainers(self):
        picker = Path("scripts/pick_topic.py").read_text(encoding="utf-8")
        self.assertIn("stickman scenes, props and diagrams", picker)
        self.assertNotIn("real stock footage", picker)
        self.assertNotIn("VIDEO_VISUAL_CHECK", picker)


if __name__ == "__main__":
    unittest.main()
