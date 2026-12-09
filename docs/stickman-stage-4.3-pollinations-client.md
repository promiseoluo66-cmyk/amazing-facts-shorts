# Stage 4.3 — Pollinations image client

**Status:** Implemented and offline-verified  
**Date:** 9 December 2026  
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Branch:** `docs/stickman-completion-roadmap`

## Delivered

- Added `scripts/stickman/assets/pollinations_client.py` as a separate, opt-in image HTTP client under the existing Stickman package.
- Reuses `scripts/stickman/pollinations_credentials.py`; credentials are read only when `generate_image` is called and are validated by the existing `sk_` server-key reader.
- Uses Python standard-library `urllib`; no runtime dependency was added.
- Uses the verified `https://gen.pollinations.ai/image/{prompt}` route, URL-encodes the prompt as one path segment and sends the key only in the Bearer Authorization header.
- Default per-attempt timeout is 30 seconds. The configured total-attempt limit is validated to 1–3; default is 3.
- Retries only connection/time-out failures and HTTP 500, 502, 503 or 504. Backoff is exponential (1 second, then 2 seconds) and capped at 2 seconds.
- Does not retry HTTP 429 or other HTTP 4xx responses. HTTP redirects are rejected so authorization headers cannot be forwarded to another origin.
- Returns image bytes, content type and status code. Errors expose only a safe category/status; they do not include the key, prompt, URL or raw provider response/error text.
- Importing or constructing the client does not make a network request. The client is not referenced by production workflows.

## Offline verification

All tests use injected fake transports and sleep functions. No test contacts Pollinations.

- **RED:** Make video validation Run #550 failed before implementation as expected: 244 tests ran, 19 failed because the client module did not exist. The video job was skipped. [Run #550](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48254582888)
- **GREEN:** Stickman unit tests Run #148 passed **244 tests** in 6.53 seconds; the `python -m compileall -q scripts/stickman` step also passed. [Run #148](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48254711991)
- **Final regression:** Make video validation Run #553 passed **245 unittest tests** in 5.707 seconds. The verbose log confirms all 20 Pollinations client tests and all 5 credential tests passed, including redirect rejection. The video job was skipped. [Run #553](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48255378512)

## Boundaries retained

- No live Pollinations API call, image generation, balance lookup or credit spend.
- No secret value was accessed, displayed or committed. Task 4.2 remains owner-action-required until the private repository secret is independently confirmed.
- No production workflow, schedule, Graphify workflow, upload, Telegram delivery, YouTube publishing, merge or deployment was changed or performed.
- Stage 4.4's five-second inter-request delay and Stage 4.5's HTTP 429 policy remain separate planned tasks. The Stage 4.3 client intentionally does not retry 429.
- Live generation remains disabled pending account-specific balance, selected-model price/licence review and separate explicit approval.

## Files

- `scripts/stickman/assets/__init__.py`
- `scripts/stickman/assets/pollinations_client.py`
- `tests/test_pollinations_client.py`
- `docs/stickman-stage-4.3-pollinations-client.md`

Implementation commit: `3b87012b507bceaa7b26f17154ad9c8352c886f0`. Final test coverage commit: `49d1bb0ffc48bd7ab4dadc11acbd95d95ad12a70`.
