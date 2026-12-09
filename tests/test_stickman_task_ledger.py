"""Offline contract checks for the Stickman master task ledger."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class StickmanTaskLedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "stickman_pipeline/task_ledger.json").read_text(encoding="utf-8"))

    def test_unique_task_ids_and_required_fields(self):
        tasks = self.data["tasks"]
        ids = [task["id"] for task in tasks]
        self.assertTrue(tasks)
        self.assertEqual(len(ids), len(set(ids)))
        for task in tasks:
            self.assertTrue(task["title"])
            self.assertIn(task["status"], {"planned", "in_progress", "complete", "owner_action_required"})
            for key in ("owner", "implementation_files", "test_or_check", "approval_gate"):
                self.assertTrue(task[key])

    def test_stage_dependencies_resolve_and_are_acyclic(self):
        stages = {stage["id"]: stage for stage in self.data["stages"]}
        for stage in stages.values():
            self.assertTrue(set(stage["depends_on"]).issubset(stages),
                            f"unresolved dependency in stage {stage['id']}: {stage['depends_on']}")
            self.assertNotIn(stage["id"], stage["depends_on"])
        self.assertTrue({"1.2", "1.3", "1.4", "1.5", "1.6", "1.7"}.issubset(stages))
        self.assertEqual(stages["2"]["depends_on"], ["1.7"])
        self.assertEqual(stages["1.7"]["status"], "complete")
        self.assertIn("run #452", stages["1.7"]["evidence"])
        visiting, visited = set(), set()

        def visit(node):
            self.assertNotIn(node, visiting, "cycle at " + node)
            if node in visited:
                return
            visiting.add(node)
            for dependency in stages[node]["depends_on"]:
                visit(dependency)
            visiting.remove(node)
            visited.add(node)

        for node in stages:
            visit(node)

    def test_stage2_and_stage3_completion_are_evidence_backed(self):
        stages = {stage["id"]: stage for stage in self.data["stages"]}
        tasks = {task["id"]: task for task in self.data["tasks"]}
        self.assertEqual(stages["2"]["status"], "complete")
        self.assertIn("run #471", stages["2"]["evidence"])
        self.assertTrue(all(tasks[f"2.{i}"]["status"] == "complete" for i in range(1, 11)))
        self.assertEqual(stages["3"]["status"], "complete")
        self.assertIn("Run #142", stages["3"]["evidence"])
        self.assertIn("Run #536", stages["3"]["evidence"])
        self.assertIn("owner in chat", stages["3"]["evidence"])
        self.assertEqual(stages["3"]["name"], "Visual scene planning with Wekoya DeepSeek")
        self.assertEqual(stages["4"]["name"], "Pollinations image and sprite asset engine")
        self.assertEqual(tasks["3.1"]["status"], "complete")
        self.assertIn("scripts/generate_script.py", tasks["3.7"]["implementation_files"])
        self.assertIn("scripts/pick_topic.py", tasks["3.7"]["implementation_files"])
        self.assertIn("Run #142", tasks["3.7"]["test_or_check"])
        self.assertIn("Final acceptance self-review", tasks["3.7"]["review"])
        self.assertNotIn("pending explicit owner review", tasks["3.7"]["review"])
        self.assertEqual(tasks["3.2"]["status"], "complete")
        self.assertIn("Run #489", tasks["3.2"]["test_or_check"])
        self.assertIn("ad1994ad2417718bc4f22729c1ee90b6a4f05cd3", tasks["3.2"]["test_or_check"])
        self.assertIn("185 tests", tasks["3.2"]["test_or_check"])
        self.assertIn("real MP4 render integration test passed", tasks["3.2"]["test_or_check"])
        self.assertIn("regression tests", tasks["3.1"]["test_or_check"])

    def test_safety_gates_and_source_documents(self):
        gates = " ".join(self.data["global_gates"])
        self.assertIn("explicit approval", gates)
        self.assertIn("Graphify", gates)
        self.assertIn("private-upload", gates)
        for path in self.data["source_documents"]:
            self.assertTrue((ROOT / path).is_file(), path)


if __name__ == "__main__":
    unittest.main()
