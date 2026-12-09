"""Canonical version-one master character prompt for the Stickman asset pipeline.

This module is deliberately opt-in: importing it or building the prompt does
not read credentials, instantiate a provider client, or make a network call.
"""
from __future__ import annotations

from scripts.stickman.assets.pollinations_client import (
    PollinationsImageClient,
    PollinationsImageResponse,
)

MASTER_CHARACTER_ID = "fact-shock-mascot-v1"

_MASTER_CHARACTER_PROMPT = (
    "Create one original, polished 2D cartoon stickman mascot as a clean "
    "character reference illustration. Show exactly one full-body character, "
    "front-facing and centered, with the complete head, torso, both arms, "
    "both hands, both legs and both feet fully visible and not cropped. "
    "The character has a large white round head with clearly visible expressive "
    "eyes, eyebrows and mouth; a backward cobalt-blue cap; a cobalt-blue hoodie; "
    "thin articulated black stick limbs (both arms and legs) with clear joints; simple "
    "white gloves; and blue-and-white sneakers. Preserve a classic readable "
    "stickman silhouette rather than realistic human anatomy or bulky limbs. "
    "Give the mascot a friendly, curious, energetic expression suitable for "
    "factual storytelling. Use smooth confident outlines, professional "
    "illustrated shapes, subtle restrained cel shading and clean polished "
    "2D cartoon rendering. Keep the same head shape, facial features, cap, "
    "hoodie, glove and shoe details, body proportions and silhouette consistent "
    "across any future views of this exact character. Keep the whole character "
    "visible; do not crop the hands or feet or change it into a realistic human. "
    "Place the single character against a plain neutral background with "
    "generous empty space around the body. No text, no logos, no watermark, "
    "no extra characters, no props, no collage, no photorealism and no 3D rendering."
)


def build_master_character_prompt() -> str:
    """Return the immutable prompt for the versioned master character."""
    return _MASTER_CHARACTER_PROMPT


def generate_master_character_design(
    client: PollinationsImageClient,
) -> PollinationsImageResponse:
    """Generate the master reference using an explicitly supplied image client.

    The caller must separately authorize and arrange any live provider call.
    This adapter intentionally owns no credentials, networking, retries,
    pacing, file writes, image validation or caching.
    """
    generate_image = getattr(client, "generate_image", None)
    if not callable(generate_image):
        raise TypeError("client must provide a callable generate_image method")
    return generate_image(build_master_character_prompt())
