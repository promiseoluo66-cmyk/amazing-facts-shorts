"""Offline contract checks for the Stickman master task ledger."""
import json
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class StickmanTaskLedgerTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.data=json.loads((ROOT/"stickman_pipeline/task_ledger.json").read_text(encoding="utf-8"))
 def test_unique_task_ids_and_required_fields(self):
  tasks=self.data["tasks"]; ids=[t["id"] for t in tasks]
  self.assertTrue(tasks); self.assertEqual(len(ids),len(set(ids)))
  for t in tasks:
   self.assertTrue(t["title"]); self.assertIn(t["status"],{"planned","complete"})
   for key in ("owner","implementation_files","test_or_check","approval_gate"): self.assertTrue(t[key])
 def test_stage_dependencies_resolve_and_are_acyclic(self):
  stages={s["id"]:s for s in self.data["stages"]}
  for s in stages.values():
   self.assertTrue(set(s["depends_on"]).issubset(stages), f"unresolved dependency in stage {s['id']}: {s['depends_on']}")
   self.assertNotIn(s["id"],s["depends_on"])
  self.assertTrue({"1.2","1.3","1.4","1.5","1.6","1.7"}.issubset(stages))
  self.assertEqual(stages["2"]["depends_on"], ["1.7"])\n  self.assertEqual(stages["1.7"]["status"], "complete")\n  self.assertIn("run #452", stages["1.7"]["evidence"])
  visiting=set(); visited=set()
  def visit(n):
   self.assertNotIn(n,visiting,"cycle at "+n)
   if n in visited:return
   visiting.add(n)
   for d in stages[n]["depends_on"]:visit(d)
   visiting.remove(n);visited.add(n)
  for n in stages:visit(n)
 def test_safety_gates_and_source_documents(self):
  gates=" ".join(self.data["global_gates"]); self.assertIn("explicit approval",gates);self.assertIn("Graphify",gates);self.assertIn("private-upload",gates)
  for p in self.data["source_documents"]:self.assertTrue((ROOT/p).is_file(),p)
if __name__=="__main__":unittest.main()
