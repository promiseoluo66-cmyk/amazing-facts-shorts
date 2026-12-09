# Stage 4.6 — Master character design contract

**Status:** Offline implementation verified; actual reference-image generation is owner-action-required  
**Date:** 9 December 2026  
**Branch:** `docs/stickman-completion-roadmap`

## Delivered

- Added `scripts/stickman/assets/master_character.py`.
- Defined the stable identity `fact-shock-mascot-v1` and one deterministic full-body master-character prompt.
- The canonical visual direction is a polished 2D cartoon stickman with a round expressive head, visible eyes/eyebrows/mouth, articulated limbs, complete clothing, a clear silhouette and a neutral uncluttered background.
- The prompt's current default signature outfit is a cobalt-blue hoodie, charcoal trousers and light sneakers. Story-specific clothes, accessories and props remain separate future assets.
- Added `generate_master_character_design(client)`, a deliberately small adapter that requires an explicitly injected client, calls its existing `generate_image(prompt)` exactly once and returns the response unchanged.
- The module does not create a client, read credentials, make requests on import, save files, validate image bytes, cache assets or modify the renderer. The existing Pollinations client remains the sole network owner; image validation and asset metadata are later Stage 4 tasks.
- Added offline contract and layout tests in `tests/test_master_character.py` and `tests/test_master_character_layout.py`.

## Test-first and correction history

- **RED:** Make video validation Run #48275524401 ran 264 tests and failed with one expected import error because `master_character.py` did not yet exist. [Run #48275524401](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48275524401)
- The first implementation run exposed a wording mismatch between the prompt and one assertion; the prompt was clarified, and the layout tests were tightened to assert the intended one-character composition.
- An intermediate test run also exposed a second overly broad wording assertion. The assertion was aligned with the prompt's explicit wording; no provider or renderer behavior was changed.
- **Final GREEN — Make video validation:** Run #48277096682 passed **272 unittest tests in 5.775s**. Python syntax compilation and FFmpeg/font setup passed. The production video and script-failed jobs were skipped. [Run #48276612790](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48277096682)
- **Final GREEN — Stickman unit tests:** Run #48277096694 passed **272 pytest tests in 6.77s**; `python -m compileall -q scripts/stickman` passed. [Run #48276612724](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48277096694)

## Review

A read-only self-review of the Stage 4.6 change set confirmed that the new module delegates to the existing client and does not introduce a second HTTP client, renderer, credential path, or production workflow integration. No Critical or Important issue was identified. A separate reviewer subagent was not available, so this is an author self-review rather than an independent review.

## Remaining owner action — required before task completion

The code contract is implemented and offline-tested, but **no actual master character image has been generated or visually approved**. Stage 4.2 remains `owner_action_required`, and live Pollinations generation can consume account credits. Before the real reference image can be produced, the owner must privately confirm the Actions secret, check the chosen model's current price and licence, and separately approve a controlled live request. Until then, task 4.6 remains `owner_action_required`; it must not be reported as fully complete.

## Safety and scope

- No API key or credential value was read, printed, changed or committed.
- No live Pollinations request, image generation, balance lookup or credit spend.
- No Telegram message, production dispatch, video generation, upload, publishing or schedule change.
- No Graphify change, merge, deployment or release.
- Only the working branch `docs/stickman-completion-roadmap` was changed; `main` was not modified.

## Files

- `scripts/stickman/assets/master_character.py`
- `tests/test_master_character.py`
- `tests/test_master_character_layout.py`
- `docs/superpowers/specs/2026-12-09-master-character-design.md`
- `docs/superpowers/plans/2026-12-09-master-character-design.md`

Implementation and final verification commit: `5a93fed41906559c21ea211afe87595908e919b5`.
