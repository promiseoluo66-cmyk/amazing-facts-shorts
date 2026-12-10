#!/usr/bin/env python3
"""Restore the first three Mascot PNG layers from embedded Base64 WebP payloads.

The payloads use high-quality WebP transport with the alpha channel preserved.
This script writes transparent RGBA PNGs and refreshes their manifest checksums.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
ASSET_DIR = ROOT / "assets" / "stickman" / "characters" / "fact-shock-mascot-v1"
PAYLOAD_DIR = Path(__file__).resolve().parent / "sprite_payloads"
MANIFEST = ASSET_DIR / "asset-manifest.json"

SPRITES = {
    "head": {"size": (362, 367), "payload": "head.webp.b64"},
    "torso": {"size": (308, 349), "payload": "torso.webp.b64"},
    "upper_arm_left": {"size": (109, 238), "payload": "upper_arm_left.webp.b64"},
}


def restore_sprite(sprite_id: str, spec: dict) -> dict:
    payload_path = PAYLOAD_DIR / spec["payload"]
    encoded = payload_path.read_text(encoding="ascii").strip()
    raw = base64.b64decode(encoded, validate=True)

    with Image.open(io.BytesIO(raw)) as source:
        image = source.convert("RGBA")

    if image.size != tuple(spec["size"]):
        raise ValueError(
            f"{sprite_id}: expected dimensions {spec['size']}, got {image.size}"
        )

    alpha = image.getchannel("A")
    alpha_min, alpha_max = alpha.getextrema()
    transparent_pixels = alpha.histogram()[0]
    if alpha_min != 0 or transparent_pixels == 0:
        raise ValueError(f"{sprite_id}: transparent alpha channel was not preserved")

    output = ASSET_DIR / f"{sprite_id}.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="PNG", optimize=True)

    png_bytes = output.read_bytes()
    return {
        "file": output.name,
        "width": image.width,
        "height": image.height,
        "bytes": len(png_bytes),
        "sha256": hashlib.sha256(png_bytes).hexdigest(),
        "alpha_min": alpha_min,
        "alpha_max": alpha_max,
        "transparent_pixels": transparent_pixels,
    }


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = {entry["file"]: entry for entry in manifest["sprites"]}

    results = []
    for sprite_id, spec in SPRITES.items():
        result = restore_sprite(sprite_id, spec)
        if result["file"] not in entries:
            raise ValueError(f"Manifest has no entry for {result['file']}")
        entries[result["file"]].update(result)
        results.append(result)

    MANIFEST.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    for result in results:
        print(
            f"RESTORED {result['file']} "
            f"{result['width']}x{result['height']} "
            f"bytes={result['bytes']} sha256={result['sha256']} "
            f"transparent_pixels={result['transparent_pixels']}"
        )
    print("RESTORE_COMPLETE: 3 transparent mascot sprite PNGs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
