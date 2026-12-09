"""Additional offline layout constraints for the master character prompt."""
import unittest

from scripts.stickman.assets.master_character import build_master_character_prompt


class MasterCharacterLayoutTests(unittest.TestCase):
    def test_reference_is_one_uncropped_front_facing_full_body_character(self):
        prompt = build_master_character_prompt().casefold()
        for phrase in (
            "exactly one full-body character",
            "front-facing and centered",
            "both hands",
            "both feet",
            "fully visible and not cropped",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)

    def test_reference_is_not_a_collage_or_story_scene(self):
        prompt = build_master_character_prompt().casefold()
        for phrase in ("no collage", "no props", "no extra characters"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)


if __name__ == "__main__":
    unittest.main()
