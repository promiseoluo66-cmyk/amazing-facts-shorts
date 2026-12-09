# Stage 4.6 — Approved master stickman reference

**Status:** Complete  
**Date:** 9 December 2026  
**Branch:** `docs/stickman-completion-roadmap`  
**Character ID:** `fact-shock-mascot-v1`

## Delivered

- Kept the existing opt-in master-character adapter in `scripts/stickman/assets/master_character.py`; it still uses the existing Pollinations client only when explicitly called with an injected client. It does not add a second image client, renderer, credential path or production workflow.
- Updated the canonical prompt to match the owner-approved stickman: a large white round expressive head, backward cobalt-blue cap, cobalt-blue hoodie, thin articulated black stick arms and legs, white gloves and blue-and-white sneakers.
- Generated the approved visual using ChatGPT's image generator after the owner explicitly approved it as a temporary alternative to Pollinations. The owner confirmed that the corrected stickman image—not the earlier human-cartoon version—was the preferred mascot direction.
- Added the compact reference preview at `assets/stickman/characters/fact-shock-mascot-v1/reference.webp`. It is a valid RGB WebP, 192 × 288 pixels, 14,198 bytes. SHA-256: `cd4bc42a177844a9474a0ac05665f797c198f4ea22c2e81368373f7ba0d47682`.
- The original generated 1024 × 1536 PNG was also supplied to the owner in the conversation.

## Important animation boundary

The saved picture is a visual identity reference, not an animation-ready rig. It includes an illustrated educational setting and props; those are not part of the mascot body. The engine cannot independently move the head, arms or legs from this single flattened image.

Stage 4.7 remains the project's next asset task: generate separate transparent body-part sprites (head, torso, arms, hands, legs and feet) for the existing rig architecture. Stage 4.8 remains clothing/accessory assets. No character library or second renderer is being introduced.

## Test-first and verification evidence

- **RED — missing asset:** Make Video validation Run #570 ran 274 tests and failed on the expected missing-reference assertion before the image was committed. [Run #570](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48411073225)
- **RED — approved design contract:** Make Video validation Run #572 exposed five missing approved-design phrases in the canonical prompt. [Run #572](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48411806665)
- **RED — wording alignment:** Run #573 identified one mismatch between the prompt wording and the exact stick-limb test phrase. The prompt wording was corrected. [Run #573](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48411982400)
- **GREEN — Make Video validation:** Run #574 passed **275 unittest tests in 8.228s**. Python syntax checks, dependency installation, and FFmpeg/font setup passed. The video-production and script-failed jobs were skipped. [Run #574](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48412183701)
- **GREEN — Stickman unit tests:** Run #157 passed **275 pytest tests in 5.62s**, followed by successful `python -m compileall -q scripts/stickman`. [Run #157](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48412183651)
- The three new asset checks cover file presence, WebP format/dimensions/size, exact SHA-256 and storage under the stable character ID.

## Safety and scope

- No Pollinations API request, account balance lookup, API key access or Pollinations credit spend occurred. The alternate image generation was explicitly approved by the owner.
- Stage 4.2 remains `owner_action_required`; the private secret was not read or inspected. Completing 4.6 with the approved alternate image does not mark 4.2 complete.
- No production video was generated, no Telegram message was sent, and no upload, publishing, merge, deployment or release occurred.
- The change stayed on `docs/stickman-completion-roadmap`. The `main` branch and Graphify workflow were not modified.

## Files

- `scripts/stickman/assets/master_character.py`
- `tests/test_master_character.py`
- `tests/test_master_character_layout.py`
- `tests/test_master_character_asset.py`
- `assets/stickman/characters/fact-shock-mascot-v1/reference.webp`
- `docs/superpowers/specs/2026-12-09-master-character-design.md`
- `docs/superpowers/plans/2026-12-09-master-character-design.md`

