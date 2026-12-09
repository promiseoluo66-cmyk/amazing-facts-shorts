# Stage 4.3 — Pollinations asset client design

**Status:** Awaiting owner approval  
**Date:** 9 December 2026  
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Branch:** `docs/stickman-completion-roadmap`

## Intent

Add a small, separately testable Pollinations image-request client for the existing Stickman asset subsystem. It will provide explicit request timeouts and a strictly bounded retry policy so transient transport/server failures cannot hang a job or trigger unbounded requests.

## Goals

- Reuse the existing `scripts/stickman/pollinations_credentials.py` reader; never duplicate credential parsing.
- Put Pollinations-specific HTTP behavior in the architecture-designated `scripts/stickman/assets/pollinations_client.py`.
- Use Python's standard-library `urllib` only; add no runtime dependency.
- Make every network behavior injectable or patchable so tests run fully offline with mocked responses.
- Set a finite per-request timeout and a finite maximum attempt count.
- Retry only transient connection/time-out failures and selected 5xx responses, with bounded backoff.
- Keep errors safe: never include the API key, Authorization header, or secret-bearing request URL in exception text or logs.
- Keep client construction/request use opt-in; do not wire it into production workflows or enable generation.

## Non-goals and safety boundaries

- No live Pollinations request, image generation, account/balance lookup, credit spend, paid balance, billing activation or auto-top-up.
- No workflow changes, scheduled jobs, automatic asset generation, production dispatch, Telegram delivery, upload, publishing, merge or deployment.
- No five-second inter-request delay (Stage 4.4).
- No special HTTP 429 policy or provider-directed rate-limit handling (Stage 4.5); Stage 4.3 must not retry 429.
- No model catalogue, prompt templates, asset caching, image transformation or image validation.
- No undocumented parameters such as `nologo=true`.

## Approaches considered

1. **Python `requests`** — familiar API and convenient response handling, but adds a dependency and requires dependency/lockfile changes for a task that needs only basic HTTP.
2. **Python standard-library `urllib` (selected)** — no new dependency, already available in the runtime, supports explicit timeouts and HTTP error inspection. It needs a thin wrapper to make transport behavior easy to mock, but keeps the project lightweight and $0.
3. **Reuse an existing general-purpose HTTP client** — no matching client is established in the Stickman package for Pollinations. Introducing coupling to an unrelated provider client would blur ownership and risks duplicating provider assumptions.

**Selected:** Option 2, as approved by the owner in chat.

## Proposed behavior

- A client instance receives the API key from the existing credential reader or an explicit test-only injection point, plus finite timeout/retry settings.
- The request uses the verified gateway `https://gen.pollinations.ai`, image route `/image/{prompt}`, and `Authorization: Bearer <sk_...>` header. The prompt is URL-encoded as a path segment; the secret is never placed in the URL.
- Default timeout proposal: 30 seconds per attempt.
- Default retry proposal: at most 3 total attempts (initial request plus no more than 2 retries), with short exponential waits capped at 2 seconds.
- Retry candidates: connection failures, socket/time-out failures and HTTP 500/502/503/504.
- Do not retry other 4xx responses, including 401/403 (credential/configuration failures), 400 (invalid request), or 429 (reserved for Stage 4.5).
- After the final attempt, raise a typed client error with a safe category/status and no secret or raw secret-bearing URL.
- Do not log request headers, credentials, prompt content or response bodies.
- Return response bytes and safe response metadata to the caller; deeper image validation and persistence belong to later asset tasks.
- Keep the client unreferenced by production workflow entry points until later stages explicitly integrate and approve it.

## Planned files and verification

- New: `scripts/stickman/assets/__init__.py` (only if required by the repository's package conventions).
- New: `scripts/stickman/assets/pollinations_client.py`.
- New: focused offline tests, likely `tests/test_pollinations_client.py`.
- New: this design record.

Tests will mock the transport and sleep/backoff seam and cover successful response handling, authorization header construction without leakage, timeout forwarding, bounded attempt count, transient retry behavior, no retry for 4xx/429, final failure behavior, and secret-safe exception text. Run the focused tests, relevant Stickman regression tests, compilation checks, and the repository CI workflow. No test may contact Pollinations.

## Builder decisions left open

The implementer may choose exact class/function names and internal helper boundaries, provided the above contract is preserved. The 30-second timeout, 3-attempt ceiling and 1/2-second backoff are proposed defaults and may be adjusted only with evidence from existing runtime constraints; they must remain finite and covered by tests.
