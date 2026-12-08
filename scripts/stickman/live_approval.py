"""Shared fail-closed approval gate for every live Stickman Wekoya request."""
import os

APPROVAL_ENV_VAR = "STICKMAN_LIVE_API_APPROVED"
APPROVAL_VALUE = "YES"


def require_live_api_approval():
    """Raise before any provider request unless the owner explicitly opted in."""
    if os.environ.get(APPROVAL_ENV_VAR) != APPROVAL_VALUE:
        raise ValueError(
            "Live Wekoya requests are blocked; explicit approval is required "
            "(set %s=YES for this run)." % APPROVAL_ENV_VAR
        )
