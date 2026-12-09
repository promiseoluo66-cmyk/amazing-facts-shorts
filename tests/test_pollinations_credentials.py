"""Stage 4.2: Pollinations credential boundary tests (offline only)."""
import os
import unittest
from unittest.mock import patch

from scripts.stickman.pollinations_credentials import (
    PollinationsCredentialError,
    get_pollinations_api_key,
)


class PollinationsCredentialTests(unittest.TestCase):
    def test_reads_secret_from_environment_without_modifying_it(self):
        secret = "sk_test_placeholder_not_a_real_credential"
        env = {"POLLINATIONS_API_KEY": secret}
        self.assertEqual(get_pollinations_api_key(env), secret)
        self.assertEqual(env["POLLINATIONS_API_KEY"], secret)

    def test_default_environment_lookup_reads_secret_name(self):
        secret = "sk_test_placeholder_not_a_real_credential"
        with patch.dict(os.environ, {"POLLINATIONS_API_KEY": secret}):
            self.assertEqual(get_pollinations_api_key(), secret)

    def test_missing_or_blank_secret_fails_closed(self):
        for env in ({}, {"POLLINATIONS_API_KEY": ""}, {"POLLINATIONS_API_KEY": "   "}):
            with self.subTest(env=env):
                with self.assertRaises(PollinationsCredentialError):
                    get_pollinations_api_key(env)

    def test_wrong_key_type_fails_without_echoing_value(self):
        bad_value = "pk_test_public_app_identifier"
        with self.assertRaises(PollinationsCredentialError) as caught:
            get_pollinations_api_key({"POLLINATIONS_API_KEY": bad_value})
        self.assertNotIn(bad_value, str(caught.exception))

    def test_secret_is_not_embedded_in_default_diagnostics(self):
        with self.assertRaises(PollinationsCredentialError) as caught:
            get_pollinations_api_key({})
        self.assertNotIn("sk_", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
