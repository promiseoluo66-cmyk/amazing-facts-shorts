

## Stage 4.2 implementation record — Pollinations credential boundary

Repository-side credential handling is implemented in `scripts/stickman/pollinations_credentials.py`: it reads `POLLINATIONS_API_KEY`, accepts only a server-side `sk_` value, and fails closed for missing, blank or invalid configuration without revealing the value. Offline coverage is in `tests/test_pollinations_credentials.py`. Exact owner-only GitHub Secret setup is documented in [Stage 4.2 credential setup](stickman-stage-4.2-pollinations-credentials.md). The actual repository Secret remains an owner action because its value must be entered through GitHub's protected Settings interface; no credential was supplied or inspected. No provider client, live call, credit spend or production workflow change was made.
