"""Tests for the offline Stickman render + quality pipeline coordinator."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.stickman import pipeline, render


class StickmanPipelineTests(unittest.TestCase):
    def test_pipeline_validates_renders_then_runs_quality_gate(self):
        quality = {"verdict": "pass", "engine": "stickman_v2", "reasons": []}
        with patch.object(pipeline, "validate_scene_files", return_value={"verdict": "pass"}) as validate, \
             patch.object(pipeline, "render_video", return_value={"verdict": "rendered"}) as render_video, \
             patch.object(pipeline, "run_quality_gate", return_value=quality) as qc:
            result = pipeline.run_pipeline("script.json", "scenes.json", "words.json",
                                           "voice.mp3", "final.mp4", "quality.json")
        self.assertEqual(result["verdict"], "pass")
        validate.assert_called_once_with("scenes.json", "script.json")
        render_video.assert_called_once()
        qc.assert_called_once_with("final.mp4", "script.json", "scenes.json", "quality.json")

    def test_piper_compound_words_match_script_tokens(self):
        script = {"scenes": [{"text": "They prefer crawling—swimming and oxygen-rich water."}]}
        words = [
            {"word": "They", "start": 0.0, "end": 0.2},
            {"word": "prefer", "start": 0.2, "end": 0.5},
            {"word": "crawling—swimming", "start": 0.5, "end": 1.0},
            {"word": "and", "start": 1.0, "end": 1.2},
            {"word": "oxygen-rich", "start": 1.2, "end": 1.8},
            {"word": "water.", "start": 1.8, "end": 2.2},
        ]
        self.assertEqual(render._tokens("crawling—swimming"), ["crawling—swimming"])
        self.assertEqual(render._tokens("oxygen-rich"), ["oxygen-rich"])
        self.assertEqual(len(render.scene_intervals(script, words)), 1)

    def test_ffmpeg_failure_diagnostic_is_bounded_and_stage_specific(self):
        from subprocess import CompletedProcess
        result = CompletedProcess(["ffmpeg"], 1, stdout="ok", stderr="filter failed")
        diagnostic = render._process_failure("render_scene_3", result)
        self.assertEqual(diagnostic["stage"], "render_scene_3")
        self.assertEqual(diagnostic["returncode"], 1)
        self.assertEqual(diagnostic["stderr"], "filter failed")

    def test_render_failure_writes_fail_report_and_skips_quality_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "quality.json"
            with patch.object(pipeline, "validate_scene_files", return_value={"verdict": "pass"}), \
                 patch.object(pipeline, "render_video", side_effect=render.RenderError(
                     "FFmpeg failed while rendering scene 2",
                     {"stage": "render_scene_2", "returncode": 1, "stderr": "Invalid filter graph"})), \
                 patch.object(pipeline, "run_quality_gate") as qc:
                result = pipeline.run_pipeline("script.json", "scenes.json", "words.json",
                                               "voice.mp3", "final.mp4", str(report))
            saved_text = report.read_text(encoding="utf-8")
            saved = json.loads(saved_text)
        self.assertEqual(result["verdict"], "fail")
        self.assertIn("render_failed:RenderError", result["reasons"])
        self.assertEqual(saved["verdict"], "fail")
        self.assertEqual(saved["diagnostic"]["stage"], "render")
        self.assertEqual(saved["diagnostic"]["error"], "FFmpeg failed while rendering scene 2")
        self.assertEqual(saved["diagnostic"]["details"]["stderr"], "Invalid filter graph")
        qc.assert_not_called()


if __name__ == "__main__":
    unittest.main()
