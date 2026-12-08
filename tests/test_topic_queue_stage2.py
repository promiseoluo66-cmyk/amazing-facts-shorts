import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from topic_queue import choose_slot,niche_for_slot,duplicate,add_topics,refill_from_curated
class TopicQueueStage2Tests(unittest.TestCase):
 def test_schedule_slots_map_to_the_three_niches(self):
  self.assertEqual(choose_slot("0 8 * * *"),"morning")
  self.assertEqual(niche_for_slot("morning"),"bizarre_history")
  self.assertEqual(niche_for_slot("midday"),"human_behavior")
  self.assertEqual(niche_for_slot("evening"),"blended")
 def test_manual_slot_can_be_selected_without_cron_edit(self):
  self.assertEqual(choose_slot("","midday"),"midday")
  self.assertEqual(choose_slot("","unknown"),"manual")
 def test_exact_and_near_duplicate_topics_are_rejected(self):
  existing=[{"topic":"Why do people copy another person's yawn"}]
  self.assertTrue(duplicate("WHY do people copy another person's yawn!",existing))
  self.assertTrue(duplicate("Why do people copy another person's yawns",existing))
  self.assertFalse(duplicate("The London Beer Flood happened in 1814",existing))
 def test_topic_refill_has_unique_ids_and_niche_metadata(self):
  rows=[];self.assertEqual(add_topics(rows,[{"topic":"New unusual history topic","query":"history archives query"}],"bizarre_history","morning"),1)
  self.assertEqual(rows[0]["id"],"T001");self.assertEqual(rows[0]["niche"],"bizarre_history")
  self.assertEqual(add_topics(rows,[{"topic":"New unusual history topic","query":"different query"}]),0)
 def test_curated_fallback_refills_empty_ready_queue(self):
  rows=[];count=refill_from_curated(rows,"human_behavior","midday",4)
  self.assertGreaterEqual(count,1);self.assertTrue(all(x["status"]=="Ready" for x in rows))
if __name__=="__main__":unittest.main()
