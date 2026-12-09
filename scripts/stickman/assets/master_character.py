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
    "The character has a large round expressive head, clearly readable eyes, "
    "eyebrows and mouth, a friendly curious energetic expression, simple "
    "articulated limbs with clear joints, and a distinctive readable silhouette. "
    "Use smooth confident outlines, professional illustrated shapes, subtle "
    "restrained cel shading and clean polished 2D cartoon rendering. "
    "The fixed signature outfit is a cobalt-blue hoodie, charcoal trousers "
    "and simple light sneakers. Keep the same head shape, facial features, "
    "body proportions, silhouette and outfit details consistent across any "
    "future views of this exact character. The character must be fully clothed; "
    "do not reduce it to bare line-art. Place the single character against a "
    "plain neutral background with a light tone with generous empty space around the body. "
    "No text, no logos, no watermark, no extra characters, no props, no collage, "
    "no photorealism and no 3D rendering."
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
