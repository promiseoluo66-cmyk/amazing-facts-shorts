"""Regression tests for the top-level Stickman Pipeline adapter."""
import unittest
from unittest.mock import patch

from stickman_pipeline.engine_v2 import run_engine_v2


class EngineV2AdapterTests(unittest.TestCase):
    @patch("stickman_pipeline.engine_v2.run_pipeline")
    def test_delegates_default_paths_and_returns_engine_result(self, run_pipeline):
        expected = {"verdict": "pass", "engine": "stickman_v2"}
        run_pipeline.return_value = expected

        result = run_engine_v2()

        self.assertIs(result, expected)
        run_pipeline.assert_called_once_with(
            script_path="output/script.json",
            scene_plan_path="output/stickman/scenes.json",
            words_path="output/voice/words.json",
            audio_path="output/voice/narration.mp3",
            video_path="output/video/final.mp4",
            quality_path="output/quality.json",
        )

    @patch("stickman_pipeline.engine_v2.run_pipeline")
    def test_forwards_custom_paths_without_rewriting_them(self, run_pipeline):
        paths = {
            "script_path": "job/script.json",
            "scene_plan_path": "job/scenes.json",
            "words_path": "job/words.json",
            "audio_path": "job/audio.mp3",
            "video_path": "job/final.mp4",
            "quality_path": "job/quality.json",
        }

        run_engine_v2(**paths)

        run_pipeline.assert_called_once_with(**paths)


if __name__ == "__main__":
    unittest.main()
