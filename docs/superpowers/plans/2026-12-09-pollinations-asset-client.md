# Pollinations Asset Client Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an offline-testable Pollinations image HTTP client with finite timeouts and bounded retries, without enabling production generation.

**Architecture:** Place provider-specific HTTP behavior in `scripts/stickman/assets/pollinations_client.py`. Reuse the existing credential reader and isolate urllib transport and sleep so unit tests can exercise all behavior without network access. Keep the client disconnected from production workflows.

**Tech Stack:** Python standard library `urllib`, `unittest`, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-09-pollinations-asset-client-design.md`

## Global Constraints

- Use Python standard-library `urllib` only; add no runtime dependency.
- Reuse `scripts/stickman/pollinations_credentials.py`.
- Default timeout is 30 seconds per attempt.
- At most 3 total attempts, with exponential waits capped at 2 seconds.
- Retry connection/time-out failures and HTTP 500/502/503/504 only.
- Never retry HTTP 429 or other 4xx responses.
- Never log or expose the API key, Authorization header, prompt, response body, or secret-bearing URL.
- Do not call Pollinations in tests or connect the client to production workflows.
- Do not implement Stage 4.4 delay or Stage 4.5 rate-limit policy.
- Do not change Graphify, main, production workflows, schedules, upload, deployment or publishing.

## Review Focus

- Empty, malformed or unsafe prompt input must not create malformed request URLs; test prompt encoding and reject empty prompts.
- Missing/invalid credentials must fail before transport is invoked; test the existing credential reader integration.
- HTTP errors may contain secret-bearing URLs; assert raised messages contain only safe status/category data.
- Retry boundaries must be exact; test transient errors, terminal errors, and 429 separately.
- Unexpected transport exceptions must not leak raw exception text; test safe wrapping and bounded attempt behavior.

---

### Task 1: Add offline tests for the client contract

**Files:**
- Create: `tests/test_pollinations_client.py`
- Create later: `scripts/stickman/assets/__init__.py`
- Create later: `scripts/stickman/assets/pollinations_client.py`

**Interfaces:**
- `PollinationsImageClient(api_key: str | None = None, timeout: float = 30.0, max_attempts: int = 3)`
- `generate_image(prompt: str) -> PollinationsImageResponse`
- `PollinationsImageResponse(image_bytes: bytes, content_type: str | None, status_code: int)`
- `PollinationsClientError` exposes safe `category` and optional `status_code`, never raw provider details.

- [ ] **Step 1: Write tests** for success, URL-encoded prompt, bearer authorization, timeout forwarding, missing credential fail-closed, transient retry, max attempt bound, capped backoff, no retry for 400/401/403/429, selected 5xx retry, safe errors, and invalid prompts.
- [ ] **Step 2: Run focused test** with `python -m unittest tests.test_pollinations_client -v`; expected initial failure because the client module is not present.
- [ ] **Step 3: Implement the minimal client** using `urllib.request.Request` and `urlopen`, with injectable internal transport/sleep seams. Keep endpoint fixed to `https://gen.pollinations.ai/image/`; URL-encode the prompt as a path segment.
- [ ] **Step 4: Run focused tests**; all client tests must pass with mocked transport and no network.
- [ ] **Step 5: Run credential tests** with `python -m unittest tests.test_pollinations_credentials -v`.

### Task 2: Regression verification and evidence

**Files:**
- Create: `docs/stickman-stage-4.3-pollinations-client.md`
- Modify: `stickman_pipeline/task_ledger.json`
- Modify: `docs/stickman-engine.md`

**Interfaces:**
- Client interface remains as defined in Task 1.
- Ledger task 4.3 may be marked complete only after local focused tests, full offline suite, compile check and successful CI evidence.

- [ ] **Step 1: Run focused tests** for the client and credential reader.
- [ ] **Step 2: Run full offline test suite** using the repository's documented CI command; record exact test count and result.
- [ ] **Step 3: Run `python -m compileall -q scripts/stickman`** and inspect exit status.
- [ ] **Step 4: Add evidence documentation** recording implementation contract, test results, CI run, and explicit no-network/no-credit boundary.
- [ ] **Step 5: Update Stage 4.3 ledger and architecture checklist** only if all required verification succeeds.
- [ ] **Step 6: Verify changed files and branch head**; do not merge or create a production release.

## Acceptance Criteria

- The client makes no request unless explicitly called by a caller; no workflow calls it.
- Tests prove the retry and timeout contract without real HTTP.
- No credentials or prompt data appear in exceptions or logs.
- No dependencies are added.
- Full offline suite and compile check pass, with CI evidence recorded.
- Stage 4.3 alone is updated; Stage 4.4 and 4.5 remain planned.
