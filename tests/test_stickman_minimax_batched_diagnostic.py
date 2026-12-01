"""Offline tests for bounded, sequential MiniMax scene batches."""
import hashlib
import json
import unittest
from unittest.mock import patch

from scripts.stickman import minimax_batched_diagnostic as diag


def scene(index):
    return {
        "script_scene_index": index, "background": "ocean", "layout": "center",
        "camera": "static", "motion": "none", "characters": [],
        "props": [{"kind": "octopus", "x": 0.5, "y": 0.5, "scale": 1}],
        "connectors": [],
    }


class FakeResponse:
    status = 200
    def __init__(self, content, finish_reason="stop"):
        self.content, self.finish_reason = content, finish_reason
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, size=-1):
        return json.dumps({
            "choices": [{"message": {"content": self.content}, "finish_reason": self.finish_reason}],
            "usage": {"prompt_tokens": 20, "completion_tokens": 100, "total_tokens": 120},
        }).encode()


class MiniMaxBatchedDiagnosticTests(unittest.TestCase):
    def test_batches_are_two_scenes_max_and_token_budget_is_bounded(self):
        self.assertEqual(diag.BATCH_SIZE, 2)
        self.assertEqual(diag.BATCH_MAX_TOKENS, 1800)
        self.assertEqual(diag.MODEL, "MiniMaxAI/MiniMax-M2.7")

    def test_missing_key_makes_no_requests(self):
        with patch.dict("os.environ", {"GONKA_API_KEY": ""}), patch(
            "scripts.stickman.minimax_batched_diagnostic.urllib.request.urlopen"
        ) as call:
            with self.assertRaises(ValueError):
                diag.run()
            call.assert_not_called()

    def test_four_valid_batches_combine_and_validate(self):
        responses = []
        for start in (0, 2, 4, 6):
            indices = list(range(start, min(start + 2, 7)))
            responses.append(FakeResponse(json.dumps([scene(i) for i in indices])))
        with patch("scripts.stickman.minimax_batched_diagnostic.urllib.request.urlopen",
                   side_effect=responses) as call:
            result = diag.run("fake-key")
        self.assertEqual(call.call_count, 4)
        self.assertEqual(result["request_count"], 4)
        self.assertEqual(result["combined_scene_count"], 7)
        self.assertTrue(result["combined_plan_valid"])
        self.assertTrue(result["approved_script_binding_valid"])

    def test_stops_after_first_invalid_batch_without_retry(self):
        responses = [FakeResponse('{"partial":', "length")]
        with patch("scripts.stickman.minimax_batched_diagnostic.urllib.request.urlopen",
                   side_effect=responses) as call:
            result = diag.run("fake-key")
        self.assertEqual(call.call_count, 1)
        self.assertEqual(result["request_count"], 1)
        self.assertFalse(result["combined_plan_valid"])
        self.assertEqual(result["batches"][0]["error"], "json_incomplete_or_invalid")

    def test_batch_output_contains_no_raw_model_text(self):
        responses = [FakeResponse(json.dumps([scene(i) for i in range(2)]))]
        with patch("scripts.stickman.minimax_batched_diagnostic.urllib.request.urlopen",
                   side_effect=responses):
            result = diag.run("fake-key")
        self.assertNotIn("raw_output", json.dumps(result))
        self.assertNotIn("octopus", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
