"""Offline tests for Stickman Engine rendering and timing."""
import unittest

from scripts.stickman import render


class StickmanRenderTests(unittest.TestCase):
    def setUp(self):
        self.script = {"narration": "Alpha fact. Beta fact.", "scenes": [
            {"text": "Alpha fact.", "visual": "A simple example"},
            {"text": "Beta fact.", "visual": "Another example"},
        ]}
        self.words = [
            {"word": "Alpha", "start": 0.0, "end": 0.4},
            {"word": "fact.", "start": 0.4, "end": 0.9},
            {"word": "Beta", "start": 1.1, "end": 1.5},
            {"word": "fact.", "start": 1.5, "end": 2.0},
        ]
        self.plan = {"scenes": [
            {"script_scene_index": 0, "background": "paper", "layout": "center",
             "camera": "static", "motion": "none", "characters": [], "props": [], "connectors": []},
            {"script_scene_index": 1, "background": "night", "layout": "wide",
             "camera": "zoom_in", "motion": "subtle_bob", "characters": [], "props": [], "connectors": []},
        ]}

    def test_scene_intervals_follow_approved_script_words(self):
        intervals = render.scene_intervals(self.script, self.words)
        self.assertEqual(intervals, [(0.0, 0.9), (1.1, 2.0)])

    def test_scene_intervals_reject_missing_or_reordered_words(self):
        with self.assertRaises(render.RenderError):
            render.scene_intervals(self.script, self.words[:2])
        changed = [dict(item) for item in self.words]
        changed[0]["word"] = "Wrong"
        with self.assertRaises(render.RenderError):
            render.scene_intervals(self.script, changed)

    def test_scene_image_is_rgb_and_exact_target_size(self):
        from PIL import Image
        image = render.render_scene_image(self.plan["scenes"][0], self.script["scenes"][0], 360, 640)
        self.assertIsInstance(image, Image.Image)
        self.assertEqual(image.mode, "RGB")
        self.assertEqual(image.size, (360, 640))
        self.assertGreater(len(set(image.getdata())), 8)

    def test_ffmpeg_filter_uses_fixed_fps_and_valid_camera_presets(self):
        filt = render.camera_filter(self.plan["scenes"][1], 60, 360, 640, 30)
        self.assertIn("zoompan", filt)
        self.assertIn("fps=30", filt)
        self.assertIn("s=360x640", filt)
        self.assertNotIn("eval", filt.lower())

    def test_unknown_camera_is_rejected(self):
        scene = dict(self.plan["scenes"][0], camera="run arbitrary command")
        with self.assertRaises(render.RenderError):
            render.camera_filter(scene, 60, 360, 640, 30)


if __name__ == "__main__":
    unittest.main()
