"""TDD contract for the Stage 4.7 transparent mascot sprite slicer.

The atlas is sliced into bilateral body parts. The written anatomy list expands
to 14 independently movable pieces: head, torso, two upper arms, two lower
arms, two hands, two upper legs, two lower legs, and two feet.
"""
import importlib
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw


MODULE = "scripts.stickman.assets.sprite_atlas"
EXPECTED_SPRITE_IDS = {
    "head",
    "torso",
    "upper_arm_left",
    "upper_arm_right",
    "lower_arm_left",
    "lower_arm_right",
    "hand_left",
    "hand_right",
    "upper_leg_left",
    "upper_leg_right",
    "lower_leg_left",
    "lower_leg_right",
    "foot_left",
    "foot_right",
}


def load_slicer():
    try:
        return importlib.import_module(MODULE)
    except ModuleNotFoundError as exc:
        if exc.name == MODULE:
            raise AssertionError(
                "Stage 4.7 slicer is not implemented yet (expected RED)"
            ) from exc
        raise


class SpriteAtlasTests(unittest.TestCase):
    def test_slicer_declares_all_fourteen_bilateral_sprite_parts(self):
        slicer = load_slicer()
        self.assertEqual(set(slicer.SPRITE_RECTS), EXPECTED_SPRITE_IDS)

    def test_background_removal_only_clears_white_connected_to_image_edge(self):
        slicer = load_slicer()
        image = Image.new("RGBA", (9, 9), (255, 255, 255, 255))
        draw = ImageDraw.Draw(image)
        draw.rectangle((2, 2, 6, 6), fill=(30, 90, 210, 255))
        draw.rectangle((3, 3, 4, 4), fill=(255, 255, 255, 255))

        cleaned = slicer.remove_connected_background(image)

        self.assertEqual(cleaned.getpixel((0, 0))[3], 0)
        self.assertEqual(cleaned.getpixel((3, 3)), (255, 255, 255, 255))
        self.assertEqual(cleaned.getpixel((2, 2)), (30, 90, 210, 255))

    def test_background_removal_preserves_existing_alpha_transparency(self):
        slicer = load_slicer()
        image = Image.new("RGBA", (5, 5), (255, 255, 255, 0))
        image.putpixel((2, 2), (255, 255, 255, 255))

        cleaned = slicer.remove_connected_background(image)

        self.assertEqual(cleaned.getpixel((0, 0))[3], 0)
        self.assertEqual(cleaned.getpixel((2, 2))[3], 255)

    def test_slicer_writes_each_component_as_a_nonempty_rgba_png(self):
        slicer = load_slicer()
        width, height = slicer.REFERENCE_ATLAS_SIZE
        atlas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        for index, rect in enumerate(slicer.SPRITE_RECTS.values(), start=1):
            ImageDraw.Draw(atlas).rectangle(
                (rect[0], rect[1], rect[2] - 1, rect[3] - 1),
                fill=(index * 10, 80, 180, 255),
            )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            atlas_path = root / "atlas.png"
            output_dir = root / "sprites"
            atlas.save(atlas_path)

            outputs = slicer.slice_sprite_atlas(atlas_path, output_dir)

            self.assertEqual(set(outputs), EXPECTED_SPRITE_IDS)
            self.assertEqual(len(list(output_dir.glob("*.png"))), 14)
            for sprite_id, output_path in outputs.items():
                self.assertTrue(output_path.is_file(), sprite_id)
                with Image.open(output_path) as sprite:
                    self.assertEqual(sprite.format, "PNG")
                    self.assertEqual(sprite.mode, "RGBA")
                    self.assertIsNotNone(sprite.getchannel("A").getbbox())


    def test_slicer_scales_existing_crop_map_to_smaller_atlas(self):
        slicer = load_slicer()
        width, height = slicer.REFERENCE_ATLAS_SIZE
        atlas = Image.new("RGB", (width, height), (255, 255, 255))
        draw = ImageDraw.Draw(atlas)
        for index, rect in enumerate(slicer.SPRITE_RECTS.values(), start=1):
            draw.rectangle(
                (rect[0] + 2, rect[1] + 2, rect[2] - 2, rect[3] - 2),
                fill=(index * 10, 80, 180),
            )
        atlas = atlas.resize((1247, 832), Image.Resampling.LANCZOS)

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            atlas_path = root / "scaled-atlas.jpg"
            output_dir = root / "sprites"
            atlas.save(atlas_path, quality=95)

            outputs = slicer.slice_sprite_atlas(atlas_path, output_dir)

            self.assertEqual(set(outputs), EXPECTED_SPRITE_IDS)
            self.assertEqual(len(list(output_dir.glob("*.png"))), 14)
            for output_path in outputs.values():
                with Image.open(output_path) as sprite:
                    self.assertEqual(sprite.mode, "RGBA")
                    self.assertEqual(sprite.getchannel("A").getextrema()[0], 0)

    def test_slicer_rejects_a_missing_atlas_without_creating_partial_outputs(self):
        slicer = load_slicer()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output_dir = root / "sprites"
            with self.assertRaises(FileNotFoundError):
                slicer.slice_sprite_atlas(root / "missing.png", output_dir)
            self.assertFalse(output_dir.exists())

    def test_sprite_crop_regions_do_not_overlap(self):
        slicer = load_slicer()
        rectangles = list(slicer.SPRITE_RECTS.values())
        for index, first in enumerate(rectangles):
            for second in rectangles[index + 1:]:
                left = max(first[0], second[0])
                top = max(first[1], second[1])
                right = min(first[2], second[2])
                bottom = min(first[3], second[3])
                self.assertFalse(
                    left < right and top < bottom,
                    f"Sprite crop regions overlap: {first} and {second}",
                )


if __name__ == "__main__":
    unittest.main()
