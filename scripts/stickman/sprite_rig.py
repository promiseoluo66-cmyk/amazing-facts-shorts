"""Manifest-verified Pillow rig for the approved 14-part mascot sprites."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Mapping

from PIL import Image, ImageOps

ASSET_SET = "fact-shock-mascot-v1"
EXPECTED_SPRITES = frozenset({
    "head", "torso",
    "upper_arm_left", "upper_arm_right",
    "lower_arm_left", "lower_arm_right",
    "hand_left", "hand_right",
    "upper_leg_left", "upper_leg_right",
    "lower_leg_left", "lower_leg_right",
    "foot_left", "foot_right",
})
TORSO_SLEEVE_CUFF_PIVOTS = {
    "left": (0.09, 0.74),
    "right": (0.9, 0.78),
}
DEFAULT_ASSET_DIR = (
    Path(__file__).resolve().parents[2]
    / "assets" / "stickman" / "characters" / ASSET_SET
)


class SpriteRigError(ValueError):
    """Raised when approved sprite assets or rig inputs are invalid."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_sprite_parts(asset_dir: str | Path | None = None) -> dict[str, Image.Image]:
    """Load all 14 approved RGBA sprites after checking the Stage 4.7 manifest."""
    root = Path(asset_dir) if asset_dir is not None else DEFAULT_ASSET_DIR
    manifest_path = root / "asset-manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SpriteRigError("Sprite asset manifest is missing or invalid") from exc

    if manifest.get("asset_set") != ASSET_SET or manifest.get("sprite_count") != 14:
        raise SpriteRigError("Sprite manifest does not identify the approved 14-part asset set")
    entries = manifest.get("sprites")
    if not isinstance(entries, list):
        raise SpriteRigError("Sprite manifest entries are invalid")

    by_file = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("file"), str):
            raise SpriteRigError("Sprite manifest contains an invalid entry")
        filename = entry["file"]
        if Path(filename).name != filename or filename in by_file:
            raise SpriteRigError("Sprite manifest contains an unsafe or duplicate filename")
        by_file[filename] = entry

    if set(by_file) != {name + ".png" for name in EXPECTED_SPRITES}:
        raise SpriteRigError("Sprite manifest must contain exactly the 14 approved body parts")

    loaded: dict[str, Image.Image] = {}
    for name in sorted(EXPECTED_SPRITES):
        filename = name + ".png"
        path = root / filename
        entry = by_file[filename]
        try:
            if not path.is_file():
                raise FileNotFoundError(filename)
            digest = _sha256(path)
            if digest != entry.get("sha256"):
                raise ValueError("SHA-256 mismatch")
            with Image.open(path) as opened:
                if opened.format != "PNG" or opened.mode != "RGBA":
                    raise ValueError("expected an RGBA PNG")
                if (opened.width, opened.height) != (
                    entry.get("width"), entry.get("height")
                ):
                    raise ValueError("dimensions do not match the manifest")
                image = opened.copy()
            alpha = image.getchannel("A")
            histogram = alpha.histogram()
            if histogram[0] == 0 or histogram[255] == 0:
                raise ValueError("transparent and opaque pixels are both required")
            loaded[name] = image
        except (OSError, ValueError) as exc:
            raise SpriteRigError(f"Invalid approved sprite {filename}: {exc}") from exc
    return loaded


def _source_side(side: str, facing: str) -> str:
    return ("right" if side == "left" else "left") if facing == "left" else side


def _part_for(
    parts: Mapping[str, Image.Image], base_name: str, side: str, facing: str
) -> Image.Image:
    sprite = parts[f"{base_name}_{_source_side(side, facing)}"]
    return ImageOps.mirror(sprite) if facing == "left" else sprite


def _attachment_pivot(base_name: str, side: str, facing: str) -> tuple[float, float]:
    """Return the source-art wrist/ankle anchor after optional facing mirror."""
    source_side = _source_side(side, facing)
    if base_name == "hand":
        pivot = (0.5, 0.9) if source_side == "left" else (0.36, 0.9)
    elif base_name == "foot":
        pivot = (0.78, 0.18) if source_side == "left" else (0.22, 0.18)
    else:
        raise SpriteRigError("No attachment pivot is defined for " + base_name)
    return (1.0 - pivot[0], pivot[1]) if facing == "left" else pivot


def _sleeve_cuff_pivot(side: str, facing: str) -> tuple[float, float]:
    """Locate the lower-arm joint on the hoodie sleeves already drawn in torso.png."""
    pivot = TORSO_SLEEVE_CUFF_PIVOTS[_source_side(side, facing)]
    return (1.0 - pivot[0], pivot[1]) if facing == "left" else pivot


def _paste_rotated(
    canvas: Image.Image,
    sprite: Image.Image,
    anchor: tuple[float, float],
    pivot: tuple[float, float],
    angle: float,
    scale: float,
) -> tuple[float, float]:
    """Place a sprite so its normalized local pivot meets a world-space joint."""
    width = max(1, round(sprite.width * scale))
    height = max(1, round(sprite.height * scale))
    resized = sprite.resize((width, height), Image.Resampling.LANCZOS)
    pivot_x, pivot_y = pivot[0] * width, pivot[1] * height
    padding = max(width, height) + 4
    padded = Image.new("RGBA", (width + 2 * padding, height + 2 * padding), (0, 0, 0, 0))
    padded.alpha_composite(resized, (padding, padding))
    center = (padding + pivot_x, padding + pivot_y)
    rotated = padded.rotate(
        angle,
        resample=Image.Resampling.BICUBIC,
        expand=False,
        center=center,
        fillcolor=(0, 0, 0, 0),
    )
    destination = (
        round(anchor[0] - center[0]),
        round(anchor[1] - center[1]),
    )
    canvas.alpha_composite(rotated, destination)

    radians = math.radians(angle)
    length = height * (1.0 - pivot[1])
    return (
        anchor[0] + math.sin(radians) * length,
        anchor[1] + math.cos(radians) * length,
    )


def render_character_layer(
    character: Mapping[str, object],
    width: int,
    height: int,
    frame_index: int = 0,
    fps: int = 30,
    asset_dir: str | Path | None = None,
    sprite_parts: Mapping[str, Image.Image] | None = None,
) -> Image.Image:
    """Assemble one articulated mascot into a transparent RGBA scene layer.

    Frame timing is deterministic: no wall clock, random state, network calls or
    provider requests are used. Idle is static; walk/run and wave are animated.
    """
    if not isinstance(width, int) or not isinstance(height, int) or width < 1 or height < 1:
        raise SpriteRigError("Sprite rig canvas dimensions must be positive integers")
    if not isinstance(frame_index, int) or frame_index < 0 or not isinstance(fps, int) or fps < 1:
        raise SpriteRigError("Sprite rig frame index and frame rate must be non-negative/positive integers")
    parts = dict(sprite_parts) if sprite_parts is not None else load_sprite_parts(asset_dir)
    if set(parts) != EXPECTED_SPRITES:
        raise SpriteRigError("Sprite rig requires exactly the 14 approved body parts")

    try:
        x = float(character["x"]) * width
        baseline = float(character["y"]) * height
        character_scale = float(character["scale"])
        facing = character.get("facing", "right")
        action = character.get("action", "idle")
    except (KeyError, TypeError, ValueError) as exc:
        raise SpriteRigError("Character placement or scale is invalid") from exc
    if (not math.isfinite(x) or not math.isfinite(baseline)
            or not math.isfinite(character_scale) or character_scale <= 0
            or facing not in ("left", "right")):
        raise SpriteRigError("Character placement, scale or facing is outside the rig contract")
    if action not in ("idle", "walk", "run", "wave", "point", "hold", "touch",
                      "present", "sit", "stand", "swim", "crouch", "climb",
                      "celebrate", "think", "lie", "shrug"):
        raise SpriteRigError(f"Unsupported sprite rig action: {action}")

    scale = character_scale * width / 1080.0 * 0.9
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    direction = -1 if facing == "left" else 1
    torso = parts["torso"]
    head = parts["head"]
    torso_height = torso.height * scale
    torso_width = torso.width * scale
    foot_height = max(parts["foot_left"].height, parts["foot_right"].height) * scale
    lower_leg_height = max(parts["lower_leg_left"].height, parts["lower_leg_right"].height) * scale
    upper_leg_height = max(parts["upper_leg_left"].height, parts["upper_leg_right"].height) * scale
    foot_ankle_fraction = 0.18
    limb_joint_fraction = 0.06
    hip_y = (
        baseline
        - foot_height * (1.0 - foot_ankle_fraction)
        - lower_leg_height * (1.0 - limb_joint_fraction)
        - upper_leg_height * (1.0 - limb_joint_fraction)
    )
    torso_top = hip_y - torso_height
    shoulder_y = torso_top + torso_height * 0.23
    head_bottom_y = torso_top + torso_height * 0.05

    animated_phase = 2.0 * math.pi * frame_index / max(1, fps * 0.8)
    swing = math.sin(animated_phase)
    is_walk = action in ("walk", "run")
    run_factor = 1.45 if action == "run" else 1.0
    wave_side = "left" if facing == "left" else "right"

    # Legs are drawn first so the torso naturally overlaps the hip joints.
    leg_ends = {}
    for side, sign in (("left", -1), ("right", 1)):
        upper_angle = 0.0
        lower_angle = 0.0
        if is_walk:
            upper_angle = (22.0 if side == "left" else -22.0) * swing * run_factor
            lower_angle = -upper_angle * 0.45 + (12.0 * run_factor if swing < 0 else 0.0)
        elif action == "sit":
            upper_angle = 68.0 * sign
            lower_angle = -upper_angle * 0.7
        elif action == "run":
            upper_angle = (32.0 if side == "left" else -32.0) * swing
            lower_angle = -upper_angle * 0.6

        hip_anchor = (x + sign * torso_width * 0.19, hip_y)
        upper_end = _paste_rotated(
            layer, _part_for(parts, "upper_leg", side, facing),
            hip_anchor, (0.5, 0.06), upper_angle, scale,
        )
        lower_end = _paste_rotated(
            layer, _part_for(parts, "lower_leg", side, facing),
            upper_end, (0.5, 0.06), lower_angle, scale,
        )
        foot = _part_for(parts, "foot", side, facing)
        _paste_rotated(
            layer, foot, lower_end, _attachment_pivot("foot", side, facing),
            -lower_angle * 0.2, scale,
        )

    # The torso sprite already contains both hoodie sleeves. Start each
    # forearm at the actual cuff edge; drawing upper_arm PNGs again would
    # duplicate the sleeves and create detached-looking blue pieces.
    hand_anchors = {}
    for side, sign in (("left", -1), ("right", 1)):
        lower_angle = sign * 7.0
        if is_walk:
            lower_angle += (-swing if side == "left" else swing) * 28.0 * run_factor
        if action == "wave" and side == wave_side:
            lower_angle = direction * (118.0 + 8.0 * math.sin(animated_phase + 0.7))

        cuff = _sleeve_cuff_pivot(side, facing)
        elbow = (
            x + (cuff[0] - 0.5) * torso_width,
            torso_top + cuff[1] * torso_height,
        )
        hand_anchors[side] = (elbow, lower_angle)

    # Center body and head on the same vertical axis. The torso contains the
    # hoodie sleeves, so draw it first, then layer forearms over the cuffs.
    # Drawing forearms before the torso hides them and leaves floating gloves.
    _paste_rotated(
        layer, torso, (x, hip_y - torso_height * 0.5),
        (0.5, 0.5), 0.0, scale,
    )
    _paste_rotated(
        layer, head, (x, head_bottom_y),
        (0.5, 0.96), 0.0, scale,
    )
    for side, (elbow, arm_angle) in hand_anchors.items():
        wrist = _paste_rotated(
            layer, _part_for(parts, "lower_arm", side, facing),
            elbow, (0.5, 0.06), arm_angle, scale,
        )
        _paste_rotated(
            layer, _part_for(parts, "hand", side, facing),
            wrist, _attachment_pivot("hand", side, facing),
            arm_angle * 0.15, scale,
        )

    return layer


def render_characters_layer(
    characters: list[Mapping[str, object]],
    width: int,
    height: int,
    frame_index: int = 0,
    fps: int = 30,
    sprite_parts: Mapping[str, Image.Image] | None = None,
) -> Image.Image:
    """Render multiple characters into one transparent layer in stable layer order."""
    combined = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for character in sorted(characters, key=lambda item: int(item.get("layer", 20))):
        combined.alpha_composite(render_character_layer(
            character, width, height, frame_index=frame_index, fps=fps,
            sprite_parts=sprite_parts,
        ))
    return combined
