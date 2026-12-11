"""Stage 2 stationary character composition tests."""
from pathlib import Path

from PIL import Image

from scripts.stickman.render_stage2_stationary import render_preview


def test_stage2_preview_renders_full_character_with_transparency(tmp_path: Path):
    transparent_path, review_path = render_preview(tmp_path)
    assert transparent_path.is_file()
    assert review_path.is_file()

    with Image.open(transparent_path) as image:
        assert image.format == "PNG"
        assert image.mode == "RGBA"
        assert image.size == (1080, 1920)
        bounds = image.getchannel("A").getbbox()
        assert bounds is not None
        left, top, right, bottom = bounds
        assert left >= 24
        assert top >= 24
        assert right <= 1056
        assert bottom <= 1896

    with Image.open(review_path) as image:
        assert image.format == "PNG"
        assert image.mode == "RGB"
        assert image.size == (1080, 1920)
