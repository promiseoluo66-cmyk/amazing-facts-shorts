"""Read Pollinations credentials from the GitHub Actions secret environment.

This module deliberately performs no network requests and emits no credential
values. The image client is introduced separately in Stage 4.3.
"""
from collections.abc import Mapping
import os


class PollinationsCredentialError(RuntimeError):
    """Raised when the required server-side credential is unavailable."""


def get_pollinations_api_key(environ: Mapping[str, str] | None = None) -> str:
    """Return a configured server secret, failing closed without revealing it."""
    environment = os.environ if environ is None else environ
    value = environment.get("POLLINATIONS_API_KEY")
    if not isinstance(value, str) or not value.strip():
        raise PollinationsCredentialError(
            "POLLINATIONS_API_KEY GitHub Secret is not configured"
        )
    if value != value.strip() or not value.startswith("sk_"):
        raise PollinationsCredentialError(
            "POLLINATIONS_API_KEY must be a server-side sk_ secret"
        )
    return value
