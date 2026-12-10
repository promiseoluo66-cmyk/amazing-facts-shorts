#!/usr/bin/env python3
"""Build and verify the complete Stage 4.7 sprite set from the committed atlas."""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ASSET_DIR = ROOT / "assets/stickman/characters/fact-shock-mascot-v1"
SOURCE = ASSET_DIR / "Gemini_Generated_Image_sj7em7sj7em7sj7e.jpeg"
MANIFEST = ASSET_DIR / "asset-manifest.json"
ZIP_PATH = ASSET_DIR / "stage47-sprite-assets.zip"

sys.path.insert(0, str(ROOT))
from scripts.stickman.assets.sprite_atlas import SPRITE_RECTS, slice_sprite_atlas  # noqa: E402
from PIL import Image  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"Committed source atlas missing: {SOURCE}")

    with Image.open(SOURCE) as atlas:
        source_size = atlas.size
        source_format = atlas.format
    if source_size != (1536, 1024):
        raise ValueError(
            f"Existing crop map expects 1536x1024; actual atlas is {source_size}. "
            "Stop rather than produce incorrect crops."
        )

    outputs = slice_sprite_atlas(SOURCE, ASSET_DIR)
    if set(outputs) != set(SPRITE_RECTS) or len(outputs) != 14:
        raise AssertionError("Expected exactly the 14 declared sprite parts")

    entries = []
    total_opaque_white_pixels = 0
    for sprite_id in sorted(outputs):
        path = outputs[sprite_id]
        with Image.open(path) as opened:
            image = opened.convert("RGBA")
            alpha = image.getchannel("A")
            alpha_min, alpha_max = alpha.getextrema()
            transparent_pixels = alpha.histogram()[0]
            if alpha_min != 0 or transparent_pixels == 0:
                raise AssertionError(f"{path.name}: transparent background missing")
            if image.getbbox() is None:
                raise AssertionError(f"{path.name}: empty crop")
            width, height = image.size
            # Ensure white pixels remain in the image where present in the artwork.
            white_pixels = sum(1 for pixel in image.getdata()
                               if pixel[0] > 245 and pixel[1] > 245
                               and pixel[2] > 245 and pixel[3] > 0)
            total_opaque_white_pixels += white_pixels
        entries.append({
            "file": path.name,
            "width": width,
            "height": height,
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
            "alpha_min": alpha_min,
            "alpha_max": alpha_max,
            "transparent_pixels": transparent_pixels,
            "opaque_white_pixels": white_pixels,
        })

    if total_opaque_white_pixels == 0:
        raise AssertionError("White character details were not preserved in the extracted sprites")

    manifest = {
        "asset_set": "fact-shock-mascot-v1",
        "source_atlas": SOURCE.name,
        "source_format": source_format,
        "source_dimensions": list(source_size),
        "source_sha256": sha256(SOURCE),
        "source_version": "Gemini atlas; existing 14-part crop map",
        "sprite_count": 14,
        "sprites": entries,
        "verification": {
            "all_png_rgba": True,
            "all_have_transparency": True,
            "opaque_white_details_preserved": True,
            "opaque_white_pixel_count": total_opaque_white_pixels,
            "crop_regions": "scripts/stickman/assets/sprite_atlas.py:SPRITE_RECTS",
        },
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    expected = {path.name for path in outputs.values()} | {MANIFEST.name}
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(expected):
            archive.write(ASSET_DIR / name, arcname=name)

    with zipfile.ZipFile(ZIP_PATH, "r") as archive:
        names = archive.namelist()
        bad_member = archive.testzip()
        if bad_member is not None:
            raise AssertionError(f"ZIP CRC failure: {bad_member}")
        if len(names) != 15 or set(names) != expected:
            raise AssertionError(f"ZIP must contain exactly 14 PNGs + manifest; got {names}")
        for name in names:
            if name.endswith(".png"):
                with Image.open(archive.open(name)) as embedded:
                    if embedded.format != "PNG" or embedded.mode != "RGBA":
                        raise AssertionError(f"Invalid PNG in ZIP: {name}")

    print(f"SOURCE: {SOURCE.name} {source_size[0]}x{source_size[1]} sha256={sha256(SOURCE)}")
    for entry in entries:
        print(f"VERIFIED {entry['file']} {entry['width']}x{entry['height']} "
              f"bytes={entry['bytes']} sha256={entry['sha256']} "
              f"transparent={entry['transparent_pixels']} "
              f"opaque_white={entry['opaque_white_pixels']}")
    print(f"ZIP_VERIFIED: {ZIP_PATH.name} entries=15 bytes={ZIP_PATH.stat().st_size} "
          f"sha256={sha256(ZIP_PATH)}")
    print("STAGE47_ASSETS_BUILD_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
