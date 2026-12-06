"""Offline tests for safe fixed video-engine routing."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.engine_selector import choose_engine


class EngineSelectorTests(unittest.TestCase):
    def config(self, folder, **updates):
        data = {
            "schema_version": 1,
            "mode": "fixed",
            "default_engine": "stock_footage",
            "available_engines": ["stock_footage", "json_animation"],
        }
        data.update(updates)
        path = Path(folder) / "routing.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_stock_is_default(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(choose_engine(self.config(folder)), "stock_footage")

    def test_stickman_requires_explicit_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.config(folder)
            self.assertEqual(choose_engine(path, "json_animation"), "json_animation")

    def test_environment_selection_is_allowlisted(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.config(folder)
            with patch.dict("os.environ", {"VIDEO_ENGINE": "json_animation"}):
                self.assertEqual(choose_engine(path), "json_animation")
            with patch.dict("os.environ", {"VIDEO_ENGINE": "arbitrary"}):
                with self.assertRaises(ValueError):
                    choose_engine(path)

    def test_rejects_non_stock_default_and_unimplemented_alternation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.config(folder, default_engine="json_animation")
            with self.assertRaises(ValueError):
                choose_engine(path)
            path = self.config(folder, mode="alternate")
            with self.assertRaises(ValueError):
                choose_engine(path)

    def test_rejects_unavailable_engine(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.config(folder, available_engines=["stock_footage"])
            with self.assertRaises(ValueError):
                choose_engine(path, "json_animation")


if __name__ == "__main__":
    unittest.main()
