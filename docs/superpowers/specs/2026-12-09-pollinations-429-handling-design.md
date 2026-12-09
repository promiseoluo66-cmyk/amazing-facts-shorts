# Pollinations HTTP 429 Handling Design

Date: 2026-12-09
Stage: 4.5
Status: Approved by owner — implemented and verified in Stage 4.5

## Intent

Make the Pollinations image client recover safely from HTTP 429 rate limits by respecting the provider's `Retry-After` guidance, while preventing excessive waits and preserving the existing request and retry safeguards.

## Goals

- Retry HTTP 429 responses only within the existing maximum of three total attempts.
- Parse `Retry-After` in both delta-seconds and HTTP-date formats.
- If the header is absent or invalid, use the existing bounded exponential backoff (1 second, then 2 seconds).
- Enforce a strict maximum wait of 60 seconds.
- Preserve Stage 4.4's shared five-second minimum spacing before every outbound HTTP attempt.
- Keep errors and warnings free of API keys, prompts, response bodies, and sensitive headers.
- Test all timing behavior offline with mocked responses and fake time.

## Safety behavior for waits over 60 seconds

If a valid `Retry-After` value requests more than 60 seconds, do not sleep and do not retry. Abort the current generation request immediately with a safe, specific client error and emit a warning through the Python standard logger. This prevents a GitHub Action from hanging on a provider-requested long delay.

The client will not make a direct Telegram API call. The warning will be available in the GitHub Actions log for an existing, separately approved notification workflow to relay. Adding or changing Telegram delivery is outside this task and requires its own approval.

## Retry and pacing behavior

- HTTP 429 becomes retryable, subject to the existing three-total-attempt limit.
- A final 429 is surfaced as the existing safe HTTP client error with status code 429.
- Numeric `Retry-After` values are interpreted as seconds; HTTP-date values are converted to a non-negative delay using an injectable wall clock.
- Missing or malformed values use the existing exponential backoff.
- A requested delay from 0 through 60 seconds is honored.
- Stage 4.4 pacing still runs before each outbound attempt. Because the pacer measures from the previous request start, effective waiting is the greater of the Retry-After/backoff delay and the remaining five-second pacing interval, not their sum.
- Existing retry behavior for transport failures and HTTP 500/502/503/504 remains unchanged. Other 4xx responses remain non-retryable.

## Approaches considered

1. **Respect provider guidance (selected):** Parse both standard Retry-After formats, fall back to existing backoff, and abort when the requested wait exceeds 60 seconds. Best balance of provider compliance and bounded CI execution.
2. **Fixed backoff:** Ignore Retry-After and always use local delays. Simpler, but can retry earlier than the provider allows.
3. **Fail fast:** Never retry 429. Safest for request volume, but loses safe recovery from temporary rate limits.

## Constraints and non-goals

- No live Pollinations calls, credentials access, credit spending, or paid services.
- No direct Telegram/network notification integration.
- No workflow dispatch, schedule changes, production integration, deployment, merge, release, upload, or publishing.
- No changes to the renderer, Graphify workflow, or unrelated project stages.

## Verification

Use mocked HTTP 429 responses, fake sleep and wall-clock functions, and offline tests for seconds/date parsing, missing/invalid headers, the 60-second boundary, over-cap abort and warning, retry exhaustion, and interaction with the shared request pacer. Run the full offline CI suite and Python compilation checks before marking Stage 4.5 complete.
