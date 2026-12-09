"""Offline integrity tests for the owner-approved Stage 4.6 mascot reference."""
import unittest
from pathlib import Path

from PIL import Image

from scripts.stickman.assets.master_character import MASTER_CHARACTER_ID


ROOT = Path(__file__).resolve().parents[1]
REFERENCE_IMAGE = (
    ROOT
    / "assets"
    / "stickman"
    / "characters"
    / MASTER_CHARACTER_ID
    / "reference.webp"
)


class MasterCharacterAssetTests(unittest.TestCase):
    def test_approved_reference_image_exists_and_is_valid_webp(self):
        self.assertTrue(
            REFERENCE_IMAGE.is_file(),
            f"Missing approved mascot reference: {REFERENCE_IMAGE}",
        )
        self.assertLessEqual(REFERENCE_IMAGE.stat().st_size, 16 * 1024)
        with Image.open(REFERENCE_IMAGE) as image:
            self.assertEqual(image.format, "WEBP")
            self.assertEqual(image.size, (192, 288))
            self.assertEqual(image.mode, "RGB")
            image.verify()

    def test_reference_asset_is_stored_under_the_stable_character_id(self):
        self.assertEqual(REFERENCE_IMAGE.parent.name, MASTER_CHARACTER_ID)


if __name__ == "__main__":
    unittest.main()
