# Stage 4.2 — Pollinations credential storage boundary

**Repository-side implementation:** added 9 December 2026  
**Task status:** implementation ready; owner must privately configure the GitHub Secret  
**Branch:** `docs/stickman-completion-roadmap`

## Credential contract

- Exact GitHub Actions secret name: `POLLINATIONS_API_KEY`.
- It must be a Pollinations server-side secret beginning with `sk_`, not a publishable `pk_` app identifier.
- Runtime code reads it only from the environment using `scripts/stickman/pollinations_credentials.py`.
- Missing, blank, whitespace-padded or wrong-prefix values fail closed before any provider request.
- Error messages contain the secret name and safe configuration guidance only. The value is never included in exceptions, logs, tests, artifacts or source.
- This module performs no HTTP request. Stage 4.3 will introduce the separate asset client and must call this reader.

## Owner-only GitHub setup (do not paste the key into chat)

1. Obtain/check the key privately in the Pollinations account dashboard; confirm the key budget and chosen model's price/licence first.
2. In the repository, open **Settings → Secrets and variables → Actions → New repository secret**.
3. Name it exactly `POLLINATIONS_API_KEY`; paste the secret value into GitHub's secret field and save.
4. Do not add it to repository files, workflow YAML, issue/PR comments, logs or Actions artifacts.
5. If the key is absent, the integration remains disabled. Never create a paid balance, enable auto-top-up or run image generation as part of this task.

The GitHub connector cannot securely create an Actions secret because GitHub requires the owner to submit the secret value through its protected secret-setting interface. No key was supplied to or inspected by this task, and no account access, live request or credit spend occurred.

## Offline verification

`tests/test_pollinations_credentials.py` covers environment lookup, missing/blank values, prefix validation and secret-safe errors using placeholder strings only. These tests make no network calls and do not require a real key.

## Scope boundary

Stage 4.2 does not add an image-generation client, change production workflows, enable Pollinations, or spend credits. Those belong to later approved work and remain fail-closed.
