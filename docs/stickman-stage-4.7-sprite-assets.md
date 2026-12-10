# Stage 4.7 — Sprite asset delivery

**Status: IN PROGRESS — binary repository upload and final CI acceptance are pending.**  
**Branch:** `docs/stickman-completion-roadmap`  
**Asset set:** `fact-shock-mascot-v1`  
**Date:** 10 December 2026

## Scope

Deliver 14 separate transparent RGBA PNG body-part sprites for the existing master character. The stable destination is `assets/stickman/characters/fact-shock-mascot-v1/`. This is an asset addition to the existing rig; it does not introduce another renderer or character system.

## Verified source bundle

The owner-facing ZIP is `stage47-sprite-assets.zip` (673,098 bytes; 15 archive entries: 14 PNGs and `asset-manifest.json`). ZIP SHA-256:

`29a9450a2ef8a6243c920bacd9d80f6a09ae258d52e0dae3c22195b2fae94794`

Local validation performed against the ZIP:
- 14/14 PNG signatures valid.
- 14/14 images decode as RGBA.
- 14/14 alpha channels contain fully transparent pixels (alpha minimum 0).
- 14/14 dimensions, byte sizes and SHA-256 values match the manifest.
- 14/14 alpha extrema match the manifest.

## Repository state

At audit time, branch HEAD was `e98db472f0be06485da02f048c29d4ba90744893`. The existing character directory contained `reference.webp` only; the 14 PNG files were not yet present. The manifest is recorded at the canonical character directory, but it must not be treated as proof that the PNG binaries have been uploaded.

The GitHub integration available in this session supports text-file writes and Git object operations, but does not provide a direct binary-file upload from the restored local ZIP. Therefore the PNG upload remains explicitly blocked rather than being represented as complete.

## Acceptance gates

1. [x] Recover the exact owner ZIP and verify its archive structure.
2. [x] Verify all 14 PNGs, transparency, dimensions, byte sizes and SHA-256 values against the manifest.
3. [ ] Upload all 14 PNG binaries to the canonical character directory on this branch.
4. [ ] Fetch every committed PNG from GitHub and independently recalculate its SHA-256.
5. [ ] Run the repository's full relevant test suite and all required GitHub Actions checks on the final asset commit.
6. [ ] Reconcile this report and task ledger with the final commit and CI evidence.

**Do not mark Stage 4.7 complete until gates 3–6 pass.** Do not change `main`, spend money, publish, deploy, merge or release as part of this stage.
