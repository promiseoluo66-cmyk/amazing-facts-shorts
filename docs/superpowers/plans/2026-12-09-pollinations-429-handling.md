# Pollinations HTTP 429 Handling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Retry Pollinations HTTP 429 responses safely by honoring valid `Retry-After` guidance while aborting immediately when the requested wait exceeds 60 seconds.

**Architecture:** Extend the existing opt-in `PollinationsImageClient` in place; do not add another client or orchestration layer. Parse delta-seconds and HTTP-date values, use existing exponential backoff for missing/invalid guidance, and preserve the shared Stage 4.4 pacer. Over-cap guidance produces a safe client exception and a standard-library warning; Telegram delivery remains the orchestrator's responsibility.

**Tech Stack:** Python standard library (`email.utils`, `datetime`, `logging`, `urllib`), existing unittest/pytest suite, mocked transport and fake clocks.

**Spec:** `docs/superpowers/specs/2026-12-09-pollinations-429-handling-design.md`

## Global Constraints

- Maximum total attempts remains 3.
- Maximum accepted Retry-After wait is 60 seconds; values greater than 60 abort without sleeping or retrying.
- Parse both delta-seconds and HTTP-date formats.
- Missing or invalid Retry-After uses existing backoff: 1 second, then 2 seconds.
- Shared Stage 4.4 pacing remains at least five seconds between outbound request start slots.
- No live Pollinations calls, credential access, credit spending, or paid services.
- No direct Telegram/network notification integration.
- Do not alter renderer ownership, Graphify, schedules, production dispatch, deployment, merge, release, upload, or publishing.

## Review Focus

- Negative numeric Retry-After values are invalid and fall back to local backoff; past HTTP-date values produce a zero-second delay.
- Malformed dates, non-numeric values, and timezone-naive parsing failures: fall back to bounded local backoff.
- HTTP-date values close to the 60-second boundary: calculate against the injected wall clock, not real test wall time.
- Header casing and absent headers: read Retry-After case-insensitively and safely handle missing headers.
- Over-cap value on the final permitted attempt: abort with the same safe over-cap error and warning, without another request or sleep.

---

### Task 1: Add offline tests for Retry-After parsing and retry behavior

**Files:**
- Modify: `tests/test_pollinations_client.py`
- Modify later: `scripts/stickman/assets/pollinations_client.py`

**Interfaces:**
- Existing `PollinationsImageClient(api_key, timeout, max_attempts, *, _urlopen, _sleep, _request_pacer)`.
- Add a private injectable wall-clock callable `_wall_clock: Callable[[], datetime]` to the client; default it to current UTC time.
- Add a private helper `_retry_after_seconds(value: str | None, now: datetime) -> float | None`; return `None` for absent/invalid values, otherwise a non-negative number of seconds.

- [ ] **Step 1: Write failing tests for numeric and HTTP-date Retry-After.**
  Add tests named:
  - `test_http_429_retries_after_numeric_retry_after`: mocked 429 with `Retry-After: 7`, then success; assert fake sleep includes 7 seconds and result succeeds.
  - `test_http_429_retries_after_http_date`: fixed UTC wall clock and HTTP-date 12 seconds ahead; assert a 12-second delay.
  - `test_retry_after_header_lookup_is_case_insensitive`: lowercase header key is honored.
  - `test_retry_after_in_the_past_is_zero`: a past HTTP-date yields zero delay.

- [ ] **Step 2: Run only the new tests and verify RED.**
  Run: `python -m pytest tests/test_pollinations_client.py -k 'retry_after or http_429' -q`
  Expected: FAIL because 429 is not retryable and Retry-After parsing is not implemented.

- [ ] **Step 3: Write failing tests for fallback and bounded retry behavior.**
  Add tests named:
  - `test_http_429_missing_retry_after_uses_existing_backoff`: assert 1-second fallback before the second attempt.
  - `test_http_429_invalid_retry_after_uses_existing_backoff`: malformed header falls back to 1 second.
  - `test_http_429_retries_stop_at_configured_attempt_limit`: with `max_attempts=2`, exactly two 429 requests occur and the final safe HTTP 429 error is raised.
  - `test_retry_after_exactly_60_seconds_is_allowed`: exactly 60 seconds is slept and a subsequent success is accepted.

- [ ] **Step 4: Run the fallback/boundary tests and verify RED.**
  Run: `python -m pytest tests/test_pollinations_client.py -k 'retry_after or http_429' -q`
  Expected: FAIL on the unimplemented 429 retry behavior.

- [ ] **Step 5: Write failing tests for the strict over-cap abort and warning.**
  Add tests named:
  - `test_retry_after_over_60_seconds_aborts_without_sleep_or_retry`: mocked 429 with `Retry-After: 61`; assert one transport call, no sleep, and a specific safe over-cap client error.
  - `test_retry_after_over_cap_emits_safe_warning`: capture standard logging and assert a warning is emitted without the header value, prompt, API key, or response body.
  - `test_http_date_retry_after_over_60_seconds_aborts`: date 61 seconds ahead has the same abort behavior.
  - `test_retry_after_over_cap_aborts_even_on_last_attempt`: over-cap guidance always uses the specific abort path, without sleeping or another request.

- [ ] **Step 6: Run the over-cap tests and verify RED.**
  Run: `python -m pytest tests/test_pollinations_client.py -k 'retry_after or http_429' -q`
  Expected: FAIL because the over-cap guard and warning do not yet exist.

### Task 2: Implement bounded HTTP 429 handling

**Files:**
- Modify: `scripts/stickman/assets/pollinations_client.py`
- Test: `tests/test_pollinations_client.py`

**Interfaces:**
- `_retry_after_seconds(value: str | None, now: datetime) -> float | None`: parse non-negative integer delta-seconds and RFC-compliant HTTP-date; return `None` for invalid input; clamp valid negative/past delays to zero.
- `PollinationsClientError`: preserve current safe HTTP error behavior and add a distinct safe category for Retry-After values over 60 seconds.
- `PollinationsImageClient.__init__`: add keyword-only `_wall_clock` injection for deterministic HTTP-date tests.

- [ ] **Step 1: Implement Retry-After parsing.**
  Use `email.utils.parsedate_to_datetime`; normalize dates to UTC and compare against the injected wall clock. Treat malformed or unsupported values as invalid so the caller uses existing backoff.

- [ ] **Step 2: Add 429 retry handling and the 60-second guard.**
  On HTTP 429, obtain Retry-After from the HTTPError headers. If absent/invalid, use `_backoff_seconds(attempt)`. If the parsed delay is greater than 60 seconds, log a generic warning and raise the distinct safe client error immediately. Otherwise sleep for the parsed/fallback delay and continue only if another configured attempt remains.

- [ ] **Step 3: Preserve pacing and existing retry behavior.**
  Keep `wait_for_slot()` before every outbound request. Do not change transport or 500/502/503/504 retry behavior, redirect handling, or non-retryable 4xx behavior.

- [ ] **Step 4: Run focused tests and verify GREEN.**
  Run: `python -m pytest tests/test_pollinations_client.py -k 'retry_after or http_429' -q`
  Expected: all new Retry-After and 429 tests PASS.

- [ ] **Step 5: Run the complete Pollinations client test file.**
  Run: `python -m pytest tests/test_pollinations_client.py -q`
  Expected: all existing and new client tests PASS.

### Task 3: Full regression, documentation, and evidence

**Files:**
- Modify: `docs/stickman-stage-4.4-pollinations-pacing.md` only if it needs a forward-reference correction; otherwise leave it unchanged.
- Create: `docs/stickman-stage-4.5-pollinations-429-handling.md`
- Modify: `stickman_pipeline/task_ledger.json` (mark task 4.5 complete only after all required checks pass).

- [ ] **Step 1: Run the full offline test suite.**
  Run the repository's existing Stickman unit-test and Make video validation workflows on `docs/stickman-completion-roadmap`.
  Expected: all jobs required by those workflows PASS; no live provider calls.

- [ ] **Step 2: Run Python compilation checks.**
  Run: `python -m compileall -q scripts/stickman stickman_pipeline tests`
  Expected: exit code 0.

- [ ] **Step 3: Inspect CI logs and verify safeguards.**
  Confirm the new tests ran, all prior client/credential/pacing tests remain green, no secret values appear, and no production video job or external provider call ran.

- [ ] **Step 4: Record Stage 4.5 evidence.**
  Document exact changed files, test counts/results, CI run links, and the over-cap behavior. Explicitly state that Telegram delivery is not implemented in the HTTP client and remains an orchestrator responsibility.

- [ ] **Step 5: Update the task ledger.**
  Change only task `4.5` from `planned` to `complete`, with the actual evidence and verification result. Do not mark it complete before CI passes.

- [ ] **Step 6: Review the final diff and commit the completed task.**
  Confirm only the planned files changed, the active branch is still `docs/stickman-completion-roadmap`, and `main` is untouched. Commit the Stage 4.5 implementation and evidence on the active branch only.

---

## Completion Criteria

Stage 4.5 is complete only when:
- All focused 429/Retry-After tests pass.
- The full offline regression CI suite passes.
- Python compilation succeeds.
- The 60-second over-cap case aborts immediately, emits a safe warning, and makes no second request.
- The 60-second boundary is accepted.
- Existing retry, pacing, credential, and redirect safeguards remain green.
- The evidence document and task ledger accurately reflect verified results.
