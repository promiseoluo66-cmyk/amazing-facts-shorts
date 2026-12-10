"""Stage 4.8 tests for the approved 14-part articulated mascot rig."""
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from scripts.stickman import sprite_rig


ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "assets" / "stickman" / "characters" / "fact-shock-mascot-v1"
EXPECTED = {
    "head", "torso",
    "upper_arm_left", "upper_arm_right",
    "lower_arm_left", "lower_arm_right",
    "hand_left", "hand_right",
    "upper_leg_left", "upper_leg_right",
    "lower_leg_left", "lower_leg_right",
    "foot_left", "foot_right",
}


def _fixture_assets(folder, highlight_upper_arms=False, highlight_lower_arms=False):
    folder.mkdir(parents=True, exist_ok=True)
    entries = []
    for name in sorted(EXPECTED):
        image = Image.new("RGBA", (32, 48), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        if highlight_upper_arms and name.startswith("upper_arm_"):
            color = (230, 30, 30, 255)
        elif highlight_lower_arms and name.startswith("lower_arm_"):
            color = (20, 220, 40, 255)
        else:
            color = (40, 110, 210, 255)
        draw.rounded_rectangle((8, 2, 24, 46), radius=5, fill=color)
        path = folder / (name + ".png")
        image.save(path)
        entries.append({
            "file": path.name, "width": 32, "height": 48,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    (folder / "asset-manifest.json").write_text(json.dumps({
        "asset_set": "fact-shock-mascot-v1", "sprite_count": 14,
        "sprites": entries,
    }), encoding="utf-8")


class SpriteRigAssetTests(unittest.TestCase):
    def test_loads_all_fourteen_manifest_verified_rgba_sprites(self):
        parts = sprite_rig.load_sprite_parts(ASSET_DIR)
        self.assertEqual(set(parts), EXPECTED)
        self.assertEqual(len(parts), 14)
        for name, image in parts.items():
            with self.subTest(sprite=name):
                self.assertEqual(image.mode, "RGBA")
                self.assertIsNotNone(image.getchannel("A").getbbox())
                self.assertLess(image.getchannel("A").histogram()[0], image.width * image.height)

    def test_missing_sprite_fails_closed_with_sprite_name(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _fixture_assets(root)
            (root / "hand_right.png").unlink()
            with self.assertRaisesRegex(sprite_rig.SpriteRigError, "hand_right"):
                sprite_rig.load_sprite_parts(root)

    def test_checksum_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _fixture_assets(root)
            with (root / "head.png").open("ab") as handle:
                handle.write(b"tampered")
            with self.assertRaisesRegex(sprite_rig.SpriteRigError, "head"):
                sprite_rig.load_sprite_parts(root)

    def test_composed_character_is_transparent_rgba_and_nonempty(self):
        parts = sprite_rig.load_sprite_parts(ASSET_DIR)
        character = {
            "x": 0.5, "y": 0.8, "scale": 0.8, "facing": "right",
            "pose": "standing", "action": "idle", "expression": "curious",
        }
        layer = sprite_rig.render_character_layer(character, 360, 640, sprite_parts=parts)
        self.assertEqual(layer.mode, "RGBA")
        self.assertEqual(layer.size, (360, 640))
        self.assertIsNotNone(layer.getchannel("A").getbbox())
        self.assertLess(layer.getchannel("A").histogram()[0], 360 * 640)

    def test_forearms_render_over_torso_instead_of_being_hidden(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _fixture_assets(root, highlight_lower_arms=True)
            parts = sprite_rig.load_sprite_parts(root)
            character = {"x": 0.5, "y": 0.8, "scale": 0.8,
                         "facing": "right", "pose": "standing", "action": "idle"}
            layer = sprite_rig.render_character_layer(character, 360, 640,
                                                       sprite_parts=parts)
            green_pixels = sum(
                1 for red, green, blue, alpha in layer.getdata()
                if alpha and green > 180 and red < 60 and blue < 80
            )
            self.assertGreater(green_pixels, 0)

    def test_torso_embedded_sleeves_are_not_overlaid_by_duplicate_upper_arm_sprites(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _fixture_assets(root, highlight_upper_arms=True)
            parts = sprite_rig.load_sprite_parts(root)
            character = {"x": 0.5, "y": 0.8, "scale": 0.8,
                         "facing": "right", "pose": "standing", "action": "idle"}
            layer = sprite_rig.render_character_layer(character, 360, 640,
                                                       sprite_parts=parts)
            red_pixels = sum(
                1 for red, green, blue, alpha in layer.getdata()
                if alpha and red > 200 and green < 60 and blue < 60
            )
            self.assertEqual(red_pixels, 0)

    def test_idle_pose_is_deterministic_across_frame_indices(self):
        parts = sprite_rig.load_sprite_parts(ASSET_DIR)
        character = {"x": 0.5, "y": 0.8, "scale": 0.8, "facing": "right",
                     "pose": "standing", "action": "idle"}
        first = sprite_rig.render_character_layer(character, 360, 640, 0, sprite_parts=parts)
        later = sprite_rig.render_character_layer(character, 360, 640, 23, sprite_parts=parts)
        self.assertEqual(first.tobytes(), later.tobytes())

    def test_walk_and_wave_actions_change_between_animation_frames(self):
        parts = sprite_rig.load_sprite_parts(ASSET_DIR)
        for action in ("walk", "run", "wave"):
            character = {"x": 0.5, "y": 0.8, "scale": 0.8, "facing": "right",
                         "pose": "standing", "action": action}
            first = sprite_rig.render_character_layer(character, 360, 640, 0, sprite_parts=parts)
            later = sprite_rig.render_character_layer(character, 360, 640, 8, sprite_parts=parts)
            with self.subTest(action=action):
                self.assertNotEqual(first.tobytes(), later.tobytes())

    def test_left_facing_character_is_visually_mirrored(self):
        parts = sprite_rig.load_sprite_parts(ASSET_DIR)
        base = {"x": 0.5, "y": 0.8, "scale": 0.8, "pose": "standing", "action": "idle"}
        right = sprite_rig.render_character_layer({**base, "facing": "right"}, 360, 640,
                                                   sprite_parts=parts)
        left = sprite_rig.render_character_layer({**base, "facing": "left"}, 360, 640,
                                                  sprite_parts=parts)
        self.assertNotEqual(right.tobytes(), left.tobytes())

    def test_sleeve_cuff_anchors_match_torso_art_and_mirror_with_facing(self):
        self.assertEqual(sprite_rig._sleeve_cuff_pivot("left", "right"), (0.09, 0.74))
        self.assertEqual(sprite_rig._sleeve_cuff_pivot("right", "right"), (0.9, 0.78))
        mirrored_left = sprite_rig._sleeve_cuff_pivot("left", "left")
        mirrored_right = sprite_rig._sleeve_cuff_pivot("right", "left")
        self.assertAlmostEqual(mirrored_left[0], 0.1)
        self.assertAlmostEqual(mirrored_left[1], 0.78)
        self.assertAlmostEqual(mirrored_right[0], 0.91)
        self.assertAlmostEqual(mirrored_right[1], 0.74)

    def test_glove_and_shoe_pivots_use_their_actual_wrist_and_ankle_edges(self):
        self.assertEqual(sprite_rig._attachment_pivot("hand", "left", "right"), (0.5, 0.9))
        self.assertEqual(sprite_rig._attachment_pivot("hand", "right", "right"), (0.36, 0.9))
        self.assertEqual(sprite_rig._attachment_pivot("foot", "left", "right"), (0.78, 0.18))
        self.assertEqual(sprite_rig._attachment_pivot("foot", "right", "right"), (0.22, 0.18))
        self.assertEqual(sprite_rig._attachment_pivot("hand", "left", "left"), (0.64, 0.9))
        self.assertEqual(sprite_rig._attachment_pivot("foot", "left", "left"), (0.78, 0.18))

    def test_segment_endpoint_is_measured_from_the_joint_pivot_to_the_distal_edge(self):
        canvas = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
        sprite = Image.new("RGBA", (20, 100), (30, 60, 90, 255))
        endpoint = sprite_rig._paste_rotated(
            canvas, sprite, (50, 20), (0.5, 0.1), 0.0, 1.0,
        )
        self.assertEqual(endpoint, (50.0, 110.0))


if __name__ == "__main__":
    unittest.main()
