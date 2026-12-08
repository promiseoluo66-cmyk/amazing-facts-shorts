import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import script_history
class ScriptHistoryTests(unittest.TestCase):
 def test_precheck_rejects_topic_already_used_in_topics_queue(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);script_history.HISTORY=root/"history.json";script_history.TOPICS=root/"topics.json"
   script_history.TOPICS.write_text(json.dumps([{"topic":"Used fact title","status":"Used"}]))
   with self.assertRaisesRegex(ValueError,"already used"):script_history.check("Used fact title")
 def test_registry_blocks_duplicate_topic_and_narration(self):
  with tempfile.TemporaryDirectory() as tmp:
   script_history.HISTORY=Path(tmp)/"history.json";script_history.TOPICS=Path(tmp)/"topics.json"
   script={"topic":"Unique new fact","narration":"A sample narration","research_digest":"abc"}
   script_history.register(script,"42","T001","blended","evening")
   with self.assertRaisesRegex(ValueError,"Duplicate"):script_history.register(script,"43","T002")
 def test_precheck_allows_new_topic(self):
  with tempfile.TemporaryDirectory() as tmp:
   script_history.HISTORY=Path(tmp)/"history.json";script_history.TOPICS=Path(tmp)/"topics.json"
   self.assertTrue(script_history.check("A newly researched unique topic"))
if __name__=="__main__":unittest.main()
