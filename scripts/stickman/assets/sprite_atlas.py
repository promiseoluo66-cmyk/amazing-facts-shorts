"""Deterministic Pillow slicer for the approved Stage 4.7 mascot atlas.

The atlas is a source asset only. This module extracts independently movable
body pieces; it does not implement a rig or renderer.
"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from PIL import Image, ImageDraw


# Rectangles are (left, top, right, bottom), measured from the 1536x1024
# reference atlas. They are scaled to the dimensions of the committed source.
REFERENCE_ATLAS_SIZE = (1536, 1024)

SPRITE_RECTS: dict[str, tuple[int, int, int, int]] = {
    "head": (0, 35, 362, 405),
    "torso": (362, 60, 670, 412),
    "upper_arm_left": (675, 48, 785, 286),
    "upper_arm_right": (860, 42, 960, 290),
    "lower_arm_left": (965, 48, 1070, 420),
    "lower_arm_right": (1120, 48, 1200, 420),
    "hand_left": (25, 535, 205, 810),
    "hand_right": (208, 534, 370, 810),
    "upper_leg_left": (402, 510, 505, 810),
    "upper_leg_right": (570, 508, 675, 810),
    "lower_leg_left": (735, 520, 815, 810),
    "lower_leg_right": (860, 520, 945, 810),
    "foot_left": (1005, 690, 1200, 838),
    "foot_right": (1240, 690, 1455, 838),
}


def remove_connected_background(
    image: Image.Image,
    background_rgb: tuple[int, int, int] = (255, 255, 255),
    tolerance: int = 18,
) -> Image.Image:
    """Make edge-connected near-white background transparent.

    Flood-filling only from the image border protects white details enclosed
    by non-white artwork, including the mascot's face, gloves and shoes.
    Existing alpha transparency is retained.
    """
    if tolerance < 0 or tolerance > 255:
        raise ValueError("tolerance must be between 0 and 255")
    if len(background_rgb) != 3 or any(
        channel < 0 or channel > 255 for channel in background_rgb
    ):
        raise ValueError("background_rgb must contain three 0-255 channels")

    cleaned = image.convert("RGBA").copy()
    width, height = cleaned.size
    replacement = (*background_rgb, 0)

    edge_points = (
        [(x, 0) for x in range(width)]
        + [(x, height - 1) for x in range(width)]
        + [(0, y) for y in range(1, height - 1)]
        + [(width - 1, y) for y in range(1, height - 1)]
    )
    draw = ImageDraw.Draw(cleaned)
    for point in edge_points:
        red, green, blue, alpha = cleaned.getpixel(point)
        if alpha == 0:
            continue
        if max(
            abs(red - background_rgb[0]),
            abs(green - background_rgb[1]),
            abs(blue - background_rgb[2]),
        ) <= tolerance:
            ImageDraw.floodfill(
                cleaned, point, replacement, thresh=tolerance
            )
    return cleaned


def _validate_regions(
    regions: Mapping[str, tuple[int, int, int, int]],
    image_size: tuple[int, int],
) -> None:
    if not regions:
        raise ValueError("at least one sprite region is required")
    width, height = image_size
    for sprite_id, rect in regions.items():
        if not sprite_id or len(rect) != 4:
            raise ValueError("sprite IDs and four-coordinate rectangles are required")
        left, top, right, bottom = rect
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            raise ValueError(f"sprite region {sprite_id!r} is outside the atlas")


def slice_sprite_atlas(
    atlas_path: str | Path,
    output_dir: str | Path,
    regions: Mapping[str, tuple[int, int, int, int]] = SPRITE_RECTS,
) -> dict[str, Path]:
    """Slice each declared body part into a trimmed transparent PNG."""
    source = Path(atlas_path)
    destination = Path(output_dir)
    if not source.is_file():
        raise FileNotFoundError(source)

    with Image.open(source) as opened:
        atlas = opened.convert("RGBA")
    if atlas.size == REFERENCE_ATLAS_SIZE:
        scaled_regions = dict(regions)
    else:
        scale_x = atlas.width / REFERENCE_ATLAS_SIZE[0]
        scale_y = atlas.height / REFERENCE_ATLAS_SIZE[1]
        scaled_regions = {
            sprite_id: (
                round(left * scale_x),
                round(top * scale_y),
                round(right * scale_x),
                round(bottom * scale_y),
            )
            for sprite_id, (left, top, right, bottom) in regions.items()
        }
    _validate_regions(scaled_regions, atlas.size)
    cleaned = remove_connected_background(atlas)

    # Validate all crops before creating the output directory, so a malformed
    # atlas cannot leave a misleading partial sprite set behind.
    crops: dict[str, Image.Image] = {}
    for sprite_id, rect in scaled_regions.items():
        sprite = cleaned.crop(rect)
        alpha_bounds = sprite.getchannel("A").getbbox()
        if alpha_bounds is None:
            raise ValueError(f"sprite region {sprite_id!r} is fully transparent")
        crops[sprite_id] = sprite.crop(alpha_bounds)

    destination.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, Path] = {}
    for sprite_id, sprite in crops.items():
        path = destination / f"{sprite_id}.png"
        sprite.save(path, format="PNG", optimize=True)
        outputs[sprite_id] = path
    return outputs


def main() -> int:
    """Command-line entry point for offline atlas slicing."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atlas", required=True, type=Path, help="Source transparent PNG atlas")
    parser.add_argument("--output-dir", required=True, type=Path, help="Directory for component PNG files")
    args = parser.parse_args()
    outputs = slice_sprite_atlas(args.atlas, args.output_dir)
    print(f"Wrote {len(outputs)} transparent sprite PNGs to {args.output_dir}")
    for sprite_id, path in outputs.items():
        print(f"{sprite_id}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
