"""Validate the committed Stickman implementation plan and ownership boundaries."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = ROOT / "stickman_pipeline" / "implementation_plan.json"


class StickmanImplementationPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))

    def test_unique_phase_ids_and_resolvable_dependencies(self):
        phases = self.plan["phases"]
        ids = [phase["id"] for phase in phases]
        self.assertEqual(len(ids), len(set(ids)))
        known = set(ids)
        for phase in phases:
            self.assertTrue(phase["name"])
            self.assertTrue(phase["acceptance"])
            self.assertTrue(set(phase["depends_on"]).issubset(known))
            self.assertNotIn(phase["id"], phase["depends_on"])

    def test_dependency_graph_is_acyclic(self):
        phases = {phase["id"]: phase for phase in self.plan["phases"]}
        visiting, visited = set(), set()
        def visit(node):
            if node in visiting:
                self.fail("Dependency cycle detected at phase " + node)
            if node in visited:
                return
            visiting.add(node)
            for dependency in phases[node]["depends_on"]:
                visit(dependency)
            visiting.remove(node)
            visited.add(node)
        for phase_id in phases:
            visit(phase_id)

    def test_engine_and_channel_orchestration_have_separate_owners(self):
        owners = self.plan["ownership"]
        self.assertIn("Channel-level", owners["stickman_pipeline/"])
        self.assertIn("Authoritative", owners["scripts/stickman/"])
        self.assertIn("owner approval", owners["scripts/approval_prepare.py and approval workflow"])

    def test_schedule_timezone_is_not_assumed(self):
        schedule = self.plan["schedule"]
        self.assertEqual(schedule["timezone"], "UNCONFIRMED")
        self.assertIn("Do not change cron", schedule["implementation_gate"])

    def test_stage_1_7_ledger_is_present(self):
        data = json.loads((ROOT / "stickman_pipeline" / "task_ledger.json").read_text(encoding="utf-8"))
        self.assertIn("1.7", [stage["id"] for stage in data["stages"]])
        self.assertTrue(data["tasks"])

    def test_live_services_and_upload_remain_gated(self):
        principles = " ".join(self.plan["principles"])
        self.assertIn("owner approval", principles)
        self.assertIn("explicit approval", principles)


if __name__ == "__main__":
    unittest.main()
