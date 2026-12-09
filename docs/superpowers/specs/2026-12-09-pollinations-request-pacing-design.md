# Pollinations Request Pacing Design

**Status:** Approved by project owner for design; implementation plan approval still required  
**Date:** 2026-12-09  
**Scope:** Stage 4.4 — minimum spacing between outbound Pollinations image requests

## Goal

Prevent the image client from starting outbound Pollinations HTTP requests less than five seconds apart. This is a local client-side pacing safeguard; it does not claim to enforce a provider-side quota or guarantee account compliance.

## Existing ownership

- `scripts/stickman/assets/pollinations_client.py` remains the sole owner of outbound image HTTP requests and retry attempts.
- `scripts/stickman/pipeline.py` remains the renderer, validation, and FFmpeg owner.
- No duplicate client, renderer, scheduler, or production workflow integration will be added.

## Behaviour

1. The first outbound request in a Python process starts immediately.
2. Every later outbound HTTP attempt starts no sooner than five seconds after the previous attempt started.
3. The rule applies to every retry attempt, not just the first attempt of a logical image-generation call.
4. The pacing state is shared across default client instances in the same Python process, so creating another client cannot bypass the interval.
5. The pacing lock protects reservation/start timing only. It is released before network I/O, so the limiter does not unnecessarily serialize the duration of HTTP responses.
6. Existing timeout, retry count, retryable status/transport errors, redirect rejection, response handling, and secret-safe error behaviour remain unchanged. HTTP 429 handling remains a separate Stage 4.5 task.

## Design

Introduce a small thread-safe request pacer in the existing client module. The module owns one default process-wide pacer. Each client uses that shared pacer unless a private/test dependency is injected.

The pacer uses a monotonic clock, a sleep function, a lock, and a five-second interval. Under the lock it calculates the remaining time since the last request start, sleeps for the remainder if needed, then records the new start time. The lock is released before the HTTP request begins. A monotonic clock avoids wall-clock changes affecting the interval.

Tests may inject an isolated pacer with a fake monotonic clock and fake sleep function. The fake sleep must advance the fake clock. Tests must not make live Pollinations requests, access credentials, or spend provider credits.

## Compatibility and boundaries

- Preserve the public image-client API and existing call sites.
- Use only the Python standard library; add no dependency.
- Do not alter GitHub Actions production workflow wiring or enable live generation.
- Do not access, print, or expose the GitHub secret or any credential value.
- Do not modify `main`, deploy, merge, publish, or upload generated media.
- Do not change Graphify or create a duplicate Graphify workflow.
- Stage 4.5 (HTTP 429 policy) and later Stage 4 tasks remain out of scope.

## Verification requirements

- Test that the first request is immediate.
- Test that a second request waits only for the remaining portion of the five-second interval.
- Test that separate default clients share pacing state.
- Test that retry attempts are paced as independent outbound requests.
- Test concurrent callers to confirm request starts cannot violate the interval.
- Use fake time/sleep; no test should wait five real seconds.
- Run focused client and credential tests, the full offline regression suite, and Python compilation checks.
- Record fresh GitHub Actions evidence before marking Stage 4.4 complete.
