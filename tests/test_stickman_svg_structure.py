"""RED contract tests for the SVG mascot rig and component manifest."""
import importlib
import json
import tempfile
import unittest
from pathlib import Path


PART_NAMES = {
    "head", "torso",
    "upper_arm_left", "lower_arm_left", "hand_left",
    "upper_arm_right", "lower_arm_right", "hand_right",
    "upper_leg_left", "lower_leg_left", "foot_left",
    "upper_leg_right", "lower_leg_right", "foot_right",
}


class SVGStructureTests(unittest.TestCase):
    def load_module(self, name):
        try:
            return importlib.import_module(name)
        except ModuleNotFoundError as exc:
            self.fail(
                f"RED: expected SVG rig module {name!r} is not implemented "
                f"(missing module: {exc.name})"
            )

    def write_rig(self, directory, parts=None):
        parts = parts or {name: f"{name}.svg" for name in PART_NAMES}
        for filename in parts.values():
            (directory / filename).write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                '<rect x="10" y="10" width="80" height="80" fill="#2577b8"/>'
                '</svg>',
                encoding="utf-8",
            )
        manifest = {
            "version": 1,
            "canvas": {"width": 512, "height": 768},
            "parts": parts,
            "joints": {
                "neck": {"parent": "torso", "child": "head", "pivot": [256, 170]},
                "left_shoulder": {"parent": "torso", "child": "upper_arm_left", "pivot": [190, 260]},
                "right_shoulder": {"parent": "torso", "child": "upper_arm_right", "pivot": [322, 260]},
                "left_hip": {"parent": "torso", "child": "upper_leg_left", "pivot": [220, 470]},
                "right_hip": {"parent": "torso", "child": "upper_leg_right", "pivot": [292, 470]},
            },
        }
        path = directory / "manifest.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        return path

    def test_rig_loads_all_fourteen_named_transparent_components(self):
        rig_module = self.load_module("scripts.stickman.character_svg.rig")
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            rig = rig_module.load_rig(self.write_rig(directory))
            self.assertEqual(set(rig.parts), PART_NAMES)
            self.assertEqual(rig.canvas_size, (512, 768))
            self.assertTrue(all((directory / part.source).is_file() for part in rig.parts.values()))

    def test_rig_rejects_a_manifest_missing_a_required_body_component(self):
        rig_module = self.load_module("scripts.stickman.character_svg.rig")
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            parts = {name: f"{name}.svg" for name in PART_NAMES if name != "head"}
            with self.assertRaisesRegex(rig_module.RigValidationError, "head"):
                rig_module.load_rig(self.write_rig(directory, parts))

    def test_rig_rejects_joint_pivots_outside_the_declared_canvas(self):
        rig_module = self.load_module("scripts.stickman.character_svg.rig")
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            path = self.write_rig(directory)
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifest["joints"]["neck"]["pivot"] = [900, 170]
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(rig_module.RigValidationError, "pivot"):
                rig_module.load_rig(path)


if __name__ == "__main__":
    unittest.main()
