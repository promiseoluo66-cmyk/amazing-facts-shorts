"""Stage 3.7 regression tests: no Wekoya request without explicit owner approval."""
import hashlib
import json
import os
import unittest
from unittest.mock import patch

from scripts.stickman import model_test, scene_benchmark, scene_generate


def approved_script():
    sentences = ["Fact sentence %d." % index for index in range(7)]
    return {
        "title": "Approval gate test",
        "narration": " ".join(sentences),
        "scenes": [
            {"text": sentence, "visual": "Show fact %d." % index}
            for index, sentence in enumerate(sentences)
        ],
    }


class _FakeResponse:
    status = 200
    headers = {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        body = json.dumps({"choices": [{"message": {"content": json.dumps({"ok": True})}}]})
        return body.encode("utf-8")[:size]


class LiveWekoyaApprovalTests(unittest.TestCase):
    def setUp(self):
        self.no_approval = patch.dict(os.environ, {"STICKMAN_LIVE_API_APPROVED": ""})
        self.no_approval.start()
        self.addCleanup(self.no_approval.stop)

    def test_scene_generator_blocks_before_network_without_approval(self):
        script = approved_script()
        raw = json.dumps(script, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        with patch("scripts.stickman.scene_generate.urllib.request.urlopen") as request:
            with self.assertRaisesRegex(ValueError, "explicit approval"):
                scene_generate.generate_scene_plan(
                    script, digest, api_key="test-key",
                    model=scene_generate.ALLOWED_MODELS[0],
                )
        request.assert_not_called()

    def test_model_probe_blocks_before_network_without_approval(self):
        with patch("scripts.stickman.model_test.urllib.request.urlopen", return_value=_FakeResponse()) as request:
            with self.assertRaisesRegex(ValueError, "explicit approval"):
                model_test.test_model(model_test.CANDIDATE_MODELS[0], "test-key")
        request.assert_not_called()

    def test_model_comparison_blocks_before_probe_without_approval(self):
        with patch("scripts.stickman.model_test.test_model") as probe:
            with self.assertRaisesRegex(ValueError, "explicit approval"):
                model_test.run_comparison(api_key="test-key")
        probe.assert_not_called()

    def test_scene_benchmark_blocks_before_generator_without_approval(self):
        with patch("scripts.stickman.scene_benchmark.generate_scene_plan", return_value=(None, {})) as generator:
            with self.assertRaisesRegex(ValueError, "explicit approval"):
                scene_benchmark.run_benchmark(api_key="test-key")
        generator.assert_not_called()

    def test_only_exact_yes_value_grants_explicit_approval(self):
        from scripts.stickman.live_approval import require_live_api_approval
        for value in ("yes", "true", "1", " YES ", "no"):
            with self.subTest(value=value), patch.dict(
                os.environ, {"STICKMAN_LIVE_API_APPROVED": value}
            ):
                with self.assertRaisesRegex(ValueError, "explicit approval"):
                    require_live_api_approval()
        with patch.dict(os.environ, {"STICKMAN_LIVE_API_APPROVED": "YES"}):
            self.assertIsNone(require_live_api_approval())


if __name__ == "__main__":
    unittest.main()
