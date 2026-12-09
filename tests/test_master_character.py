"""Offline tests for the Stage 4.6 master character contract."""
import unittest

from scripts.stickman.assets.pollinations_client import PollinationsClientError
from scripts.stickman.assets.master_character import (
    MASTER_CHARACTER_ID,
    build_master_character_prompt,
    generate_master_character_design,
)


class FakeImageClient:
    def __init__(self, response=None, error=None):
        self.response = response if response is not None else object()
        self.error = error
        self.prompts = []

    def generate_image(self, prompt):
        self.prompts.append(prompt)
        if self.error is not None:
            raise self.error
        return self.response


class MasterCharacterTests(unittest.TestCase):
    def test_master_character_id_is_versioned_and_stable(self):
        self.assertEqual(MASTER_CHARACTER_ID, "fact-shock-mascot-v1")

    def test_prompt_is_deterministic(self):
        self.assertEqual(
            build_master_character_prompt(),
            build_master_character_prompt(),
        )

    def test_prompt_locks_the_owner_approved_stickman_identity(self):
        prompt = build_master_character_prompt().casefold()
        required = (
            "polished 2d cartoon stickman",
            "white round head",
            "expressive",
            "eyes",
            "eyebrows",
            "thin articulated black stick limbs",
            "full-body",
            "backward cobalt-blue cap",
            "cobalt-blue hoodie",
            "white gloves",
            "blue-and-white sneakers",
            "plain neutral background",
            "single character",
        )
        for phrase in required:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)

    def test_prompt_excludes_text_logos_watermarks_and_extra_characters(self):
        prompt = build_master_character_prompt().casefold()
        for phrase in ("no text", "no logos", "no watermark", "no extra characters"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)

    def test_generation_delegates_once_and_returns_response_unchanged(self):
        response = object()
        client = FakeImageClient(response=response)

        result = generate_master_character_design(client)

        self.assertIs(result, response)
        self.assertEqual(client.prompts, [build_master_character_prompt()])

    def test_generation_rejects_client_without_generate_image(self):
        for invalid_client in (None, object(), "not a client"):
            with self.subTest(client=type(invalid_client).__name__):
                with self.assertRaises(TypeError):
                    generate_master_character_design(invalid_client)

    def test_generation_propagates_safe_client_error_unchanged(self):
        error = PollinationsClientError("http", status_code=429)
        client = FakeImageClient(error=error)

        with self.assertRaises(PollinationsClientError) as caught:
            generate_master_character_design(client)

        self.assertIs(caught.exception, error)
        self.assertEqual(client.prompts, [build_master_character_prompt()])


if __name__ == "__main__":
    unittest.main()
