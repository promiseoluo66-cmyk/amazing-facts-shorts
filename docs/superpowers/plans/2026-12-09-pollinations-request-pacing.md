# Stage 4.4 — Pollinations request pacing implementation plan

**Date:** 2026-12-09  
**Branch:** `docs/stickman-completion-roadmap`  
**Design:** [Pollinations Request Pacing Design](../specs/2026-12-09-pollinations-request-pacing-design.md)  
**Status:** Proposed — owner approval required before implementation

## Objective

Implement the approved five-second minimum interval between outbound Pollinations image HTTP attempts, including retries and calls made through separate default client instances in one Python process. Keep the change local to the existing client and its offline tests.

## Files expected to change

1. `scripts/stickman/assets/pollinations_client.py`
   - Add a small private thread-safe request pacer using `time.monotonic`, `time.sleep`, and `threading.Lock`.
   - Create one module-level default pacer shared by all normal client instances.
   - Add a private keyword-only pacer injection seam for deterministic isolated tests. Keep the public image-generation method and existing public call sites unchanged.
   - Call the pacer immediately before every `_urlopen` invocation, so each actual outbound attempt (including a retry) receives a pacing slot.
   - Keep the pacing lock released before network I/O.
   - Keep retry backoff separate: the existing `_sleep` remains responsible for retry backoff; pacing uses the pacer's own clock/sleep pair.
2. `tests/test_pollinations_client.py`
   - Add a fake monotonic clock that records and advances time when its fake sleep is called.
   - Make existing unit tests use isolated fake pacers through the existing test helper, preventing real waits and cross-test state leakage.
   - Add focused pacing, retry, shared-instance, and concurrency tests.
3. `docs/stickman-stage-4.4-pollinations-pacing.md`
   - Add only after implementation and fresh verification pass; document behaviour, tests and CI evidence.
4. `stickman_pipeline/task_ledger.json`
   - Update task 4.4 to complete only after all required verification succeeds. Preserve the existing schema and unrelated task states.

No other files are expected to change unless inspection reveals a concrete, necessary integration point; any scope expansion must be explained and approved before proceeding.

## Implementation sequence (test-first)

### Step 1 — Add deterministic test support

- Add a fake clock with a monotonic `now()` value and a `sleep(seconds)` method that records the duration and advances the clock.
- Extend the test helper to inject a fresh private pacer for ordinary tests. Do not use real five-second sleeps.
- Ensure retry backoff tests continue to inspect the client's existing backoff sleeper independently of pacing.

### Step 2 — Write failing tests (RED)

Add tests that establish:

- First outbound attempt starts immediately and does not invoke pacing sleep.
- A second outbound attempt at fake time 2.0 waits exactly the remaining 3.0 seconds.
- Two separate normal client instances share the module-level default pacer (replace that module-level object with a fake pacer during the test).
- A retry is paced as a new outbound attempt; after a failure and the existing one-second backoff, the pacing layer waits the remaining four seconds so starts remain five seconds apart.
- Concurrent callers using one pacer cannot reserve starts less than five fake seconds apart. Use threads and a thread-safe fake clock/sleeper; assert the recorded start times are spaced by at least five seconds.

Run only the focused tests and confirm they fail for the missing pacing behaviour, without contacting the network.

### Step 3 — Implement the smallest production change (GREEN)

- Add a private pacer class with a five-second interval, monotonic clock, sleeper and lock.
- Under the lock, calculate the remaining time since the prior recorded start. Sleep for any remainder, re-check monotonic time if necessary, then record the new start. The first call records and returns immediately.
- Release the lock before returning to the caller; the caller then invokes the transport.
- Define one module-level default pacer. Use it unless the private test injection is provided.
- Invoke the pacer once per loop iteration immediately before `_urlopen`.
- Do not change retryable status codes, attempt limits, HTTP 429 behaviour, error messages, credentials handling, redirects, timeouts, response parsing, or provider workflow wiring.

### Step 4 — Focused verification

Run:

```bash
python -m unittest tests.test_pollinations_client -v
python -m unittest tests.test_pollinations_credentials -v
```

If the credential test module uses a different filename, inspect the repository and run its actual test module. Confirm no test performs a real network request or sleeps for five real seconds.

### Step 5 — Full offline regression and static checks

Run the repository's documented full offline regression command (inspect current workflow/docs before selecting it), plus:

```bash
python -m compileall -q scripts/stickman
```

Check for regressions in the complete test suite, not just the new pacing tests. Use GitHub Actions as the authoritative fresh CI evidence. Do not enable live Pollinations generation or any production workflow.

### Step 6 — Reconcile documentation and ledger

Only after all focused tests, full offline tests and compilation pass:

- Add `docs/stickman-stage-4.4-pollinations-pacing.md` with the actual implementation and exact CI run links/results.
- Update only task 4.4 in `stickman_pipeline/task_ledger.json`, retaining its schema and all other task statuses.
- Fetch both files back from the branch and verify the committed content.

## Safety and scope checks

Before declaring completion, inspect the diff and confirm:

- Only the expected client, test, stage documentation and ledger files changed.
- `main` is untouched; no merge, deployment, release, publication or upload occurred.
- No live Pollinations request, image generation, balance lookup or credit spend occurred.
- No secret value was read, printed, committed or included in diagnostics.
- No production workflow integration or Graphify change occurred.
- Stage 4.5 HTTP 429 policy remains separate and unchanged.

## Completion criteria

Task 4.4 may be marked complete only when the five-second rule is covered by deterministic tests (including retries, separate default clients and concurrent callers), the focused tests pass, the full offline regression suite passes, compilation passes, and fresh GitHub Actions evidence is recorded. Otherwise leave task 4.4 incomplete and document the precise blocker.
