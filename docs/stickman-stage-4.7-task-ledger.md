# Stage 4.7 task ledger — transparent mascot sprites

**Current state:** IN PROGRESS  
**Branch:** `docs/stickman-completion-roadmap`  
**Base audited HEAD:** `e98db472f0be06485da02f048c29d4ba90744893`

| ID | Task | Status | Evidence / blocker |
|---|---|---|---|
| 4.7-01 | Recover `stage47-sprite-assets.zip` | DONE | Restored from the user's Library; 673,098 bytes. |
| 4.7-02 | Validate ZIP structure | DONE | 15 entries: 14 PNGs + manifest. |
| 4.7-03 | Validate PNG format and transparency | DONE | 14/14 RGBA PNGs; alpha minimum 0. |
| 4.7-04 | Validate dimensions, byte sizes and SHA-256 | DONE | 14/14 entries match `asset-manifest.json`. |
| 4.7-05 | Add 14 PNG binaries to `assets/stickman/characters/fact-shock-mascot-v1/` | BLOCKED | Current GitHub connector does not expose a binary upload from the restored local ZIP. The directory currently contains only `reference.webp`. |
| 4.7-06 | Verify GitHub-hosted PNG checksums | NOT STARTED | Depends on 4.7-05. |
| 4.7-07 | Run final CI on the asset commit | NOT STARTED | Existing earlier runs are not evidence for the final asset commit. |
| 4.7-08 | Final acceptance review and completion status | NOT STARTED | Must remain open until 4.7-05 through 4.7-07 pass. |

## Guardrails

- Work only on `docs/stickman-completion-roadmap`.
- Never update `main`.
- No paid services, billing, subscriptions or paid API calls.
- Do not merge, deploy, publish, release or send external messages.
- Do not mark Stage 4.7 complete without GitHub-hosted binary checksum verification and passing final CI.

## Current verified source ZIP

- File: `stage47-sprite-assets.zip`
- Size: 673,098 bytes
- SHA-256: `29a9450a2ef8a6243c920bacd9d80f6a09ae258d52e0dae3c22195b2fae94794`
