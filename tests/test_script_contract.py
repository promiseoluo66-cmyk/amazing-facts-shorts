import json, os, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from script_contract import normalize_topic_key, canonical_url, validate_facts, attach_contract

class Stage2ContractTests(unittest.TestCase):
    def setUp(self):
        self.facts=("Source: https://Example.org/a#fragment\\n"+"Fact A "*35+
                    "\\n\\nSource: https://example.org/b\\n"+"Fact B "*35)
    def script(self):
        text=["Sentence %d contains an established detail from the supplied source material."%i for i in range(1,8)]
        return {"title":"Test title","hook":text[0],"narration":" ".join(text),
          "scenes":[{"text":s,"visual":"test topic prop"} for s in text],
          "claims_to_verify":["Verified claim"],"used_sources":["Source paraphrase"]}
    def test_topic_key_normalizes_case_punctuation(self):
        self.assertEqual(normalize_topic_key("A strange—Topic!"),"a strange topic")
    def test_url_canonicalizes_and_rejects_credentials_or_bad_scheme(self):
        self.assertEqual(canonical_url("HTTPS://Example.org:443/a#x"),"https://example.org/a")
        self.assertIsNone(canonical_url("javascript:alert(1)"))
        self.assertIsNone(canonical_url("https://user:pass@example.org"))
    def test_research_requires_two_distinct_source_blocks(self):
        self.assertEqual(len(validate_facts(self.facts)),2)
        with self.assertRaises(ValueError): validate_facts("Source: https://a.example\\n"+("x "*200))
    def test_contract_binds_source_digest_urls_and_duration(self):
        script,manifest=attach_contract(self.script(),self.facts,"test topic","human_behavior","midday","T099")
        self.assertEqual(script["source_urls"],["https://example.org/a","https://example.org/b"])
        self.assertEqual(script["research_digest"],manifest["research_digest"])
        self.assertEqual(script["target_duration_seconds"],45)
        self.assertEqual(script["topic_id"],"T099")
        self.assertEqual(len(script["claim_evidence"]),1)
    def test_contract_rejects_scene_narration_drift(self):
        script=self.script();script["scenes"][0]["text"]="Changed words"
        with self.assertRaisesRegex(ValueError,"match the approved narration"):attach_contract(script,self.facts,"topic")
if __name__=="__main__": unittest.main()
