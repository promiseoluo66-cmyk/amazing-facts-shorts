"""Render a still Fact Shock mascot composition for Stage 2 visual review."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

from scripts.stickman.sprite_rig import render_character_layer


def render_preview(output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    # Portrait review canvas; baseline and scale are deliberately conservative
    # so the entire mascot remains visible with room around the silhouette.
    character = {
        "x": 0.5,
        "y": 0.82,
        "scale": 1.0,
        "facing": "right",
        "pose": "standing",
        "action": "idle",
        "expression": "curious",
    }
    layer = render_character_layer(character, 1080, 1920, frame_index=0, fps=30)
    alpha = layer.getchannel("A")
    bounds = alpha.getbbox()
    if bounds is None:
        raise RuntimeError("Stationary character render is empty")
    left, top, right, bottom = bounds
    margin = 24
    if left < margin or top < margin or right > 1080 - margin or bottom > 1920 - margin:
        raise RuntimeError(f"Character is clipped or too close to canvas edge: {bounds}")

    transparent_path = output_dir / "fact-shock-stage2-character.png"
    layer.save(transparent_path, format="PNG", optimize=True)

    review = Image.new("RGBA", layer.size, (238, 241, 246, 255))
    draw = ImageDraw.Draw(review)
    # A subtle baseline makes foot placement easier to judge.
    draw.line((80, bottom, 1000, bottom), fill=(180, 188, 199, 255), width=2)
    review.alpha_composite(layer)
    review_path = output_dir / "fact-shock-stage2-review.png"
    review.convert("RGB").save(review_path, format="PNG", optimize=True)
    return transparent_path, review_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("output/stage2"))
    args = parser.parse_args()
    for path in render_preview(args.output_dir):
        print(f"Rendered: {path} ({path.stat().st_size} bytes)")
