"""Render a still Fact Shock mascot proof using the established Pillow rig."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

from scripts.stickman.sprite_rig import load_sprite_parts, render_character_layer


def render_stationary_character(output_dir: Path, scale: float = 1.0) -> tuple[Path, Path]:
    """Render transparent master PNG and a neutral-background review PNG."""
    output_dir.mkdir(parents=True, exist_ok=True)
    parts = load_sprite_parts()
    character = {
        "x": 0.5,
        "y": 0.88,
        "scale": scale,
        "facing": "right",
        "pose": "standing",
        "action": "idle",
        "expression": "happy",
    }
    layer = render_character_layer(
        character, 1080, 1920, frame_index=0, fps=30, sprite_parts=parts,
    )
    bbox = layer.getchannel("A").getbbox()
    if bbox is None:
        raise RuntimeError("Stationary character render is empty")
    left, top, right, bottom = bbox
    if left <= 0 or top <= 0 or right >= 1080 or bottom >= 1920:
        raise RuntimeError(f"Character is clipped by the canvas: {bbox}")

    master = output_dir / "fact-shock-stationary-transparent.png"
    preview = output_dir / "fact-shock-stationary-preview.png"
    layer.save(master, format="PNG", optimize=True)

    background = Image.new("RGBA", layer.size, (245, 248, 252, 255))
    background.alpha_composite(layer)
    background.convert("RGB").save(preview, format="PNG", optimize=True)
    print(f"Transparent master: {master} ({layer.width}x{layer.height})")
    print(f"Review preview: {preview}")
    print(f"Character alpha bounds: {bbox}")
    return master, preview


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("output/stage-2"))
    parser.add_argument("--scale", type=float, default=1.0)
    args = parser.parse_args()
    if not 0.4 <= args.scale <= 1.5:
        parser.error("--scale must be between 0.4 and 1.5")
    render_stationary_character(args.output_dir, args.scale)


if __name__ == "__main__":
    main()
