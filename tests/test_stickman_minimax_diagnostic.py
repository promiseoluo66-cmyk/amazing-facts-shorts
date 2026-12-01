"""Offline tests for the MiniMax-only diagnostic."""
import json
import unittest
from unittest.mock import patch
from scripts.stickman import minimax_diagnostic as diag

class FakeResponse:
    status = 200
    def __init__(self, content, finish_reason="stop"):
        self.content = content
        self.finish_reason = finish_reason
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, size=-1):
        envelope = {"choices":[{"message":{"content":self.content},"finish_reason":self.finish_reason}],
                    "usage":{"prompt_tokens":10,"completion_tokens":20,"total_tokens":30}}
        return json.dumps(envelope).encode()

class MiniMaxDiagnosticTests(unittest.TestCase):
    def test_model_is_minimax_only_and_token_budget_is_increased(self):
        self.assertEqual(diag.MODEL, "MiniMaxAI/MiniMax-M2.7")
        self.assertGreater(diag.MAX_TOKENS, 2600)
        self.assertEqual(diag.TIMEOUT_SECONDS, 90)

    def test_missing_key_makes_no_request(self):
        with patch.dict("os.environ", {"GONKA_API_KEY": ""}), patch("scripts.stickman.minimax_diagnostic.urllib.request.urlopen") as call:
            with self.assertRaises(ValueError):
                diag.run()
            call.assert_not_called()

    def test_valid_plan_is_detected_without_exposing_output(self):
        import hashlib
        raw = diag.json.dumps(diag.SCRIPT, ensure_ascii=False, separators=(",", ":")).encode()
        digest = hashlib.sha256(raw).hexdigest()
        plan = {"schema_version":1,"source_script_sha256":digest,"scenes":[]}
        for i in range(7):
            plan["scenes"].append({"script_scene_index":i,"background":"ocean","layout":"center","camera":"static","motion":"none","characters":[],"props":[{"kind":"octopus","x":0.5,"y":0.5,"scale":1}],"connectors":[]})
        content = json.dumps(plan)
        with patch("scripts.stickman.minimax_diagnostic.urllib.request.urlopen", return_value=FakeResponse(content)) as call:
            result = diag.run("fake-key")
        self.assertEqual(call.call_count, 1)
        self.assertTrue(result["json_parse_valid"])
        self.assertTrue(result["schema_valid"])
        self.assertTrue(result["approved_script_binding_valid"])
        self.assertNotIn("raw_output", result)
        self.assertNotIn(content, json.dumps(result))

    def test_incomplete_json_is_identified_without_raw_output(self):
        with patch("scripts.stickman.minimax_diagnostic.urllib.request.urlopen", return_value=FakeResponse('{"schema_version":1,"scenes":[', "length")):
            result = diag.run("fake-key")
        self.assertEqual(result["error"], "json_incomplete_or_invalid")
        self.assertFalse(result["json_parse_valid"])
        self.assertEqual(result["completion_finish_reason"], "length")
        self.assertNotIn("raw_output", result)

if __name__ == "__main__":
    unittest.main()
