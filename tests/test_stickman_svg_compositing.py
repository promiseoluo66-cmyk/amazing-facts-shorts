"""RED contract tests for one-time SVG rasterization and Pillow frame compositing."""
import importlib
import json
from pathlib import Path

import pytest
from PIL import Image


PART_NAMES = (
    "head", "torso",
    "upper_arm_left", "lower_arm_left", "hand_left",
    "upper_arm_right", "lower_arm_right", "hand_right",
    "upper_leg_left", "lower_leg_left", "foot_left",
    "upper_leg_right", "lower_leg_right", "foot_right",
)


def _renderer_module():
    name = "scripts.stickman.character_svg.renderer"
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(
            f"RED: expected SVG compositing module {name!r} is not implemented "
            f"(missing module: {exc.name})",
            pytrace=False,
        )


def _assets(directory: Path):
    parts = {}
    for index, name in enumerate(PART_NAMES):
        filename = f"{name}.svg"
        parts[name] = filename
        color = f"#{(37 + index * 7) % 256:02x}{(119 + index * 5) % 256:02x}{(184 + index * 3) % 256:02x}"
        (directory / filename).write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
            f'<rect x="15" y="15" width="70" height="70" rx="8" fill="{color}"/>'
            '</svg>',
            encoding="utf-8",
        )
    manifest = {
        "version": 1,
        "canvas": {"width": 128, "height": 192},
        "parts": parts,
        "joints": {
            "neck": {"parent": "torso", "child": "head", "pivot": [64, 48]},
            "left_shoulder": {"parent": "torso", "child": "upper_arm_left", "pivot": [42, 76]},
            "right_shoulder": {"parent": "torso", "child": "upper_arm_right", "pivot": [86, 76]},
            "left_hip": {"parent": "torso", "child": "upper_leg_left", "pivot": [50, 125]},
            "right_hip": {"parent": "torso", "child": "upper_leg_right", "pivot": [78, 125]},
        },
    }
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def test_prepare_rasterizes_each_component_once_and_reuses_cached_png_layers(tmp_path):
    renderer_module = _renderer_module()
    _assets(tmp_path)
    renderer = renderer_module.SVGCharacterRenderer(tmp_path, canvas_size=(128, 192))

    first = renderer.prepare()
    second = renderer.prepare()

    assert set(first) == set(PART_NAMES)
    assert first is second
    assert all(isinstance(layer, Image.Image) and layer.mode == "RGBA" for layer in first.values())


def test_each_frame_is_composited_by_pillow_as_a_transparent_rgba_image(tmp_path):
    renderer_module = _renderer_module()
    _assets(tmp_path)
    renderer = renderer_module.SVGCharacterRenderer(tmp_path, canvas_size=(128, 192))

    frame = renderer.render_frame(pose={})

    assert isinstance(frame, Image.Image)
    assert frame.mode == "RGBA"
    assert frame.size == (128, 192)
    assert frame.getchannel("A").getbbox() is not None


def test_joint_pose_changes_composited_pixels_without_replacing_cached_layers(tmp_path):
    renderer_module = _renderer_module()
    _assets(tmp_path)
    renderer = renderer_module.SVGCharacterRenderer(tmp_path, canvas_size=(128, 192))
    cached = renderer.prepare()

    neutral = renderer.render_frame(pose={})
    moved = renderer.render_frame(pose={"head": {"angle": 25}})

    assert neutral.tobytes() != moved.tobytes()
    assert renderer.prepare() is cached
