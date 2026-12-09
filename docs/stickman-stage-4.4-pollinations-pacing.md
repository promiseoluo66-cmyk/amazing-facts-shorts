# Stage 4.4 — Pollinations request pacing

**Status:** Implemented and offline-verified  
**Date:** 9 December 2026  
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Branch:** `docs/stickman-completion-roadmap`

## Delivered

- Added a private, thread-safe `_RequestPacer` to the existing `scripts/stickman/assets/pollinations_client.py` module.
- The first outbound request slot is immediate. Every later slot is at least five seconds after the previous slot.
- A single module-level default pacer is shared by all normal `PollinationsImageClient` instances in the same Python process.
- The pacing check runs immediately before every transport invocation, so retry attempts also receive their own pacing slot.
- The lock is held only while waiting for and reserving a slot; it is released before the transport call.
- Uses `time.monotonic`, `time.sleep` and `threading.Lock`; no dependency was added.
- Added a private pacer injection seam for deterministic tests. Fake clocks/sleepers prevent real five-second waits.
- Existing retry count, retryable status codes, HTTP 429 handling, backoff policy, redirect rejection, timeout, response parsing, credentials and safe error messages remain unchanged.

## Test coverage

Four new tests cover:
1. First request is immediate; a second request at fake time 2 seconds waits exactly the remaining 3 seconds.
2. Separate default client instances share the same pacing state.
3. Retry attempts are paced independently after the existing retry backoff.
4. Concurrent callers reserve slots under the thread-safe lock at five-second intervals.

All Pollinations client and credential tests use mocked transports. No test calls Pollinations or spends credits.

## Verification evidence

- **RED:** Make video validation Run #554 failed as expected before the implementation: 249 tests ran and the four new pacing tests errored because `_RequestPacer` did not yet exist. [Run #554](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48265486379)
- **GREEN — unittest:** Make video validation Run #556 passed **249 tests** in 8.162 seconds. The log confirms every Pollinations client test passed. [Run #556](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48265730225)
- **GREEN — pytest and compilation:** Stickman unit tests Run #149 passed **249 tests** in 9.78 seconds, and `python -m compileall -q scripts/stickman` passed. [Run #149](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48265730158)

## Boundaries retained

- No live Pollinations API request, image generation, balance lookup or credit spend.
- No credential value was accessed, displayed, committed or included in diagnostics.
- No production workflow integration, schedule change, Graphify change, deployment, merge, release, upload, Telegram delivery or YouTube publishing.
- Stage 4.5 HTTP 429 policy remains separate and unchanged.
- `main` was not modified.

## Files

- `scripts/stickman/assets/pollinations_client.py`
- `tests/test_pollinations_client.py`
- `docs/stickman-stage-4.4-pollinations-pacing.md`
- `stickman_pipeline/task_ledger.json` (task 4.4 only)

Implementation commit: `c4967be670a6e533f9283dabf9690f128db96fd7`.

## Final review

A read-only self-review checked the implementation against the approved plan and the six-file change set. No Critical or Important findings were identified. A separate reviewer subagent was not available, so this is not an independent review.
