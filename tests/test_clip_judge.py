import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import clip_judge


class GeminiSearchImprovementTests(unittest.TestCase):
    def test_flash_lite_is_tried_before_regular_flash_with_regular_backup(self):
        ranked = clip_judge.rank_models([
            "gemini-3.8-flash",
            "gemini-3.7-flash",
            "gemini-3.6-flash",
            "gemini-3.6-flash-lite",
            "gemini-3.5-flash-lite",
        ])
        self.assertEqual(
            ranked[:3],
            ["gemini-3.6-flash-lite", "gemini-3.8-flash", "gemini-3.7-flash"],
        )

    def make_gemini(self):
        # Construct the client without making a real API request.
        client = clip_judge.Gemini.__new__(clip_judge.Gemini)
        client.key = "test-key"
        client.models = ["gemini-2.5-flash"]
        client.calls = 0
        client.failures = 0
        client.note = ""
        client.used_model = ""
        return client

    def test_gemini_uses_visual_rejection_reason_to_write_new_pixabay_terms(self):
        client = self.make_gemini()
        response = {
            "candidates": [{
                "content": {
                    "parts": [{
                        "text": '["molten lava", "volcanic eruption", "glowing rock"]'
                    }]
                }
            }]
        }
        with patch.object(clip_judge, "http_json", return_value=(200, response)) as request:
            result = client.improve_queries(
                "Why volcanoes glow",
                "The lava is extremely hot.",
                "flowing lava",
                "The preview showed a barbecue grill instead of volcanic lava",
                ["flowing lava", "volcano"]
            )

        self.assertEqual(result, ["molten lava", "volcanic eruption", "glowing rock"])
        url, payload, headers, timeout = request.call_args.args
        self.assertIn("generativelanguage.googleapis.com", url)
        self.assertIn("barbecue grill", payload["contents"][0]["parts"][0]["text"])
        self.assertIn("flowing lava, volcano", payload["contents"][0]["parts"][0]["text"])
        self.assertEqual(headers, {"x-goog-api-key": "test-key"})
        self.assertEqual(client.calls, 1)
        self.assertEqual(client.used_model, "gemini-2.5-flash")

    def test_gemini_filters_previously_tried_and_duplicate_terms(self):
        client = self.make_gemini()
        response = {
            "candidates": [{
                "content": {
                    "parts": [{
                        "text": '["flowing lava", "Molten lava", "molten lava", "volcanic eruption"]'
                    }]
                }
            }]
        }
        with patch.object(clip_judge, "http_json", return_value=(200, response)):
            result = client.improve_queries(
                "Volcanoes", "Lava flows.", "flowing lava", "Wrong scene",
                ["flowing lava"]
            )
        self.assertEqual(result, ["Molten lava", "volcanic eruption"])

    def test_gemini_failure_blocks_instead_of_using_another_provider(self):
        client = self.make_gemini()
        with patch.object(clip_judge, "http_json", return_value=(429, {"error": "rate limited"})) as request, \
             patch.object(clip_judge.time, "sleep"):
            with self.assertRaisesRegex(RuntimeError, "Gemini could not generate improved Pixabay searches"):
                client.improve_queries("Topic", "Sentence", "visual", "reason", ["visual"])
        self.assertIn("generativelanguage.googleapis.com", request.call_args.args[0])
        self.assertEqual(request.call_count, 2)
        self.assertEqual(client.calls, 2)
        self.assertIn("last HTTP 429", client.note)

    def test_retries_transient_503_then_succeeds_on_same_model(self):
        client = self.make_gemini()
        response = {
            "candidates": [{
                "content": {"parts": [{"text": '["honey bee", "bee on flower", "nectar collection"]'}]}
            }]
        }
        with patch.object(
            clip_judge, "http_json",
            side_effect=[(503, {"error": "overloaded"}), (200, response)]
        ) as request, patch.object(clip_judge.time, "sleep") as sleeper:
            result = client.improve_queries(
                "Honeybees", "A bee collects nectar.", "bee on flower",
                "The first preview did not clearly show nectar collection.", ["bee on flower"]
            )
        self.assertEqual(result, ["honey bee", "nectar collection"])
        self.assertEqual(request.call_count, 2)
        sleeper.assert_called_once_with(20)
        self.assertEqual(client.used_model, "gemini-2.5-flash")
        self.assertEqual(client.failures, 0)

    def test_falls_back_to_next_model_after_retrying_transient_failures(self):
        client = self.make_gemini()
        client.models = ["gemini-3.8-flash", "gemini-3.7-flash"]
        response = {
            "candidates": [{
                "content": {"parts": [{"text": '["bee collecting nectar", "flower closeup"]'}]}
            }]
        }
        with patch.object(
            clip_judge, "http_json",
            side_effect=[
                (503, {"error": "overloaded"}),
                (503, {"error": "overloaded"}),
                (200, response),
            ]
        ) as request, patch.object(clip_judge.time, "sleep"):
            result = client.improve_queries(
                "Honeybees", "A bee collects nectar.", "bee on flower",
                "The first model was temporarily unavailable.", ["bee on flower"]
            )
        self.assertEqual(result, ["bee collecting nectar", "flower closeup"])
        self.assertEqual(request.call_count, 3)
        self.assertEqual(client.calls, 3)
        self.assertEqual(client.used_model, "gemini-3.7-flash")

    def test_gemini_call_budget_is_respected(self):
        client = self.make_gemini()
        client.calls = clip_judge.MAX_GEMINI_CALLS
        with self.assertRaisesRegex(RuntimeError, "Gemini is unavailable"):
            client.improve_queries("Topic", "Sentence", "visual", "reason", ["visual"])


if __name__ == "__main__":
    unittest.main()
