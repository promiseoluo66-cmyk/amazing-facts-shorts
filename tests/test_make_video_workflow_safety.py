"""Regression checks for the Stickman production workflow and safe result persistence."""
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "make-video.yml"


class MakeVideoWorkflowSafetyTests(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_optional_video_artifact_is_staged_only_when_present(self):
        self.assertIn("git add -A -- output/jobs data/youtube", self.text)
        self.assertIn(
            "          if [ -f output/video/final.mp4 ]; then\n"
            "            git add -A -- output/video/final.mp4\n"
            "          fi",
            self.text,
        )

    def test_video_production_has_only_the_explicit_dispatch_trigger(self):
        self.assertIn("  workflow_run:\n    workflows: [\"Script generator\"]\n    types: [completed]", self.text)
        self.assertIn("  video:\n    if: github.event_name == 'workflow_dispatch'", self.text)
        self.assertNotIn("github.event_name == 'workflow_dispatch' || (github.event_name == 'workflow_run'", self.text)

    def test_script_failure_notification_remains_workflow_run_based(self):
        self.assertIn("  script-failed:\n    if: github.event_name == 'workflow_run'", self.text)

    def test_stickman_engine_is_the_only_active_renderer(self):
        self.assertIn("WEKOYA_API_KEY: ${{ secrets.WEKOYA_API_KEY }}", self.text)
        self.assertIn("STICKMAN_MODEL: deepseek-v4.1-flash", self.text)
        self.assertIn("python3 -m scripts.stickman.scene_generate --model \"$STICKMAN_MODEL\"", self.text)
        self.assertIn("python3 -m scripts.stickman.pipeline", self.text)
        self.assertNotIn("PIXABAY_API_KEY", self.text)
        self.assertNotIn("GROQ_API_KEY", self.text)
        self.assertNotIn("GONKA_API_KEY", self.text)
        self.assertNotIn("scripts/make_gate.sh", self.text)
        self.assertNotIn("scripts/footage.py", self.text)

    def test_stickman_scene_plan_is_kept_with_the_video_artifact(self):
        self.assertIn("output/stickman/scenes.json", self.text)
        self.assertIn("output/quality.json", self.text)
        self.assertIn("output/video/final.mp4", self.text)


    def test_legacy_pixabay_footage_workflow_is_paused(self):
        active_workflow = ROOT / ".github" / "workflows" / "footage.yml"
        preserved_source = ROOT / "legacy" / "paused-workflows" / "footage.yml.disabled"
        self.assertFalse(active_workflow.exists())
        self.assertTrue(preserved_source.is_file())
        footage = preserved_source.read_text(encoding="utf-8")
        self.assertIn("PAUSED legacy workflow source", footage)
        self.assertIn("PIXABAY_API_KEY", footage)


if __name__ == "__main__":
    unittest.main()
