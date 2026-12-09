# Stage 4.5 — Pollinations HTTP 429 handling

Date: 2026-12-09
Status: Complete — offline verification passed
Branch: `docs/stickman-completion-roadmap`

## Implementation

Extended the existing opt-in client in `scripts/stickman/assets/pollinations_client.py`; no second client or orchestration layer was introduced.

- Parses `Retry-After` delta-seconds and RFC HTTP-date values.
- Reads the header case-insensitively, including ordinary mappings and HTTP header objects.
- Uses the injected UTC wall clock for deterministic HTTP-date calculations.
- Missing, malformed, negative, or unsupported values fall back to the existing bounded delays (1 second, then 2 seconds).
- Accepts delays from 0 through exactly 60 seconds.
- A valid delay greater than 60 seconds immediately aborts, without sleeping or retrying, including on the final configured attempt.
- Over-cap aborts emit a generic standard-logger warning and a safe `PollinationsClientError` with category `retry_after_limit` and HTTP status 429. The warning and exception do not include the prompt, API key, provider response body, or requested header value.
- The existing three-total-attempt limit and Stage 4.4 shared five-second request pacing remain in place. The pacer runs before each outbound attempt; its wait is not added to the provider delay.
- Other 5xx retry handling, transport retry handling, redirect rejection, and non-retryable 4xx handling remain unchanged.

Telegram notification delivery is not implemented in this HTTP client. The generic warning is available in GitHub Actions logs for a separately approved orchestration/notification path. No Telegram integration or external message was added.

## Test-first evidence

The test-only commit `325ab8b9c74c09ff7b8eada5262b8f586adfe193` ran before implementation. Make video validation Run #48270384835 failed as expected: the new 429 cases exposed the missing retry parser, wall-clock injection, retry handling, and over-cap warning/error behavior. The RED run executed 262 tests and reported 4 failures and 9 errors attributable to the unimplemented behavior.

Implementation commit: `202347d78209a5c545e61dfd7f2b2766824a8081`

## GREEN verification

Both full offline workflows passed on the implementation commit:

1. [Stickman unit tests — Run #48271433863](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48271433863): `python -m pytest -q` — **262 passed in 9.41s**; `python -m compileall -q scripts/stickman` — passed.
2. [Make video validation — Run #48271434358](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48271434358): offline unittest regression suite — **262 tests passed in 5.652s**; Python syntax check and FFmpeg/font setup — passed. The production video job and script-failed job were skipped.

The first implementation verification passed 262 tests. A final review then added a regression case for an extremely large numeric Retry-After header: the RED run exposed an integer-to-float overflow. The parser was hardened to compare bounded decimal text before conversion, so untrusted oversized values now enter the same safe over-cap abort path.

The added regression test was confirmed RED in [Make video validation — Run #48271902693](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48271902693): 263 tests ran and the new case failed with the expected `OverflowError` before the fix.

Final GREEN verification on commit `f8a20a4311eb4c3f938a5bdfffe23537cd30f488`:

1. [Stickman unit tests — Run #48272060819](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48272060819): **263 passed in 9.28s**; `python -m compileall -q scripts/stickman` passed.
2. [Make video validation — Run #48272060698](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48272060698): **263 unittest tests passed in 8.527s**; Python syntax check and FFmpeg/font setup passed. The production video job and script-failed job were skipped.

The full suite includes all 14 Retry-After/429 cases plus existing credential, request-pacing, redirect, transport, renderer, workflow-safety, and repository regression tests. No live Pollinations request or other provider request was made by this task.

## Scope and safety

- No API key or credential value was read, printed, or changed.
- No live Pollinations request, credit spend, or paid service.
- No direct Telegram call or external notification.
- No production video generation, upload, publishing, schedule change, Graphify change, deployment, merge, or release.
- Only the working branch `docs/stickman-completion-roadmap` was changed; `main` remains untouched.

## Acceptance

All Stage 4.5 acceptance checks passed: parsing, fallback, case-insensitive lookup, exact 60-second boundary, over-cap abort and safe warning, bounded retries, preserved pacing, complete offline regression suite, and compilation.
