"""Contract tests for the Pollinations Stage 4.1 provider-verification record."""

from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "docs" / "stickman-stage-4.1-pollinations-verification.md"


class PollinationsStage41ResearchTests(unittest.TestCase):
    def test_research_record_covers_current_api_auth_cost_and_usage_terms(self):
        self.assertTrue(RESEARCH.is_file(), "Stage 4.1 research record is missing")
        text = RESEARCH.read_text(encoding="utf-8")
        for required in (
            "https://gen.pollinations.ai",
            "Authorization: Bearer",
            "sk_",
            "pk_",
            "Seed",
            "universal current plan called",
            "nologo",
            "upstream licence",
            "2026-11-28",
            "No image-generation request",
        ):
            with self.subTest(required=required):
                self.assertIn(required.lower(), text.lower())

    def test_ledger_records_stage_41_without_advancing_later_tasks(self):
        ledger = json.loads((ROOT / "stickman_pipeline" / "task_ledger.json").read_text(encoding="utf-8"))
        task = next(item for item in ledger["tasks"] if item["id"] == "4.1")
        stage = next(item for item in ledger["stages"] if item["id"] == "4")
        self.assertEqual(task["status"], "complete")
        self.assertIn("docs/stickman-stage-4.1-pollinations-verification.md", task["implementation_files"])
        self.assertIn("official pollinations api docs", task["test_or_check"].lower())
        self.assertEqual(stage["status"], "in_progress")
        self.assertIn("Stage 4.1 provider research completed", stage["evidence"])
        self.assertEqual(next(item for item in ledger["tasks"] if item["id"] == "4.2")["status"], "planned")

    def test_master_architecture_links_stage_41_evidence(self):
        architecture = (ROOT / "docs" / "stickman-master-architecture.md").read_text(encoding="utf-8")
        self.assertIn("Stage 4.1 implementation record — Pollinations provider verification", architecture)
        self.assertIn("stickman-stage-4.1-pollinations-verification.md", architecture)


if __name__ == "__main__":
    unittest.main()
