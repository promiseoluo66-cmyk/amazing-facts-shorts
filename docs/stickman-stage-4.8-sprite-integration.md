# Stage 4.8 — Sprite integration and articulated action preview

<badge color="success">COMPLETE</badge>

**Date:** 10 December 2026  
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Branch:** `docs/stickman-completion-roadmap`  
**Scope:** Integrate the approved Stage 4.7 14-part clothed mascot artwork into the existing Stickman Engine V2 renderer and verify basic walk/run/wave motion.

## Result

Stage 4.8 is complete. The existing renderer now loads the 14 approved sprite parts, checks them against the asset manifest, assembles the mascot using source-art attachment pivots, and produces deterministic frame-by-frame motion for walking, running and waving. It reuses the existing Pillow/FFmpeg pipeline, scene schema version 1, approved script, Piper word timings and quality gate.

The approved sprite art already contains the cap, hoodie, gloves and sneakers. No duplicate clothing artwork was generated. The torso sprite already contains both hoodie sleeves, so the rig attaches forearms at the measured sleeve cuffs instead of drawing the separate upper-arm sleeve PNGs over the torso. All 14 files are still loaded and integrity-verified.

## Implementation

| File | Change |
|---|---|
| `scripts/stickman/sprite_rig.py` | New manifest-verified 14-part loader, source-art pivots, RGBA compositing and deterministic action poses. |
| `scripts/stickman/render.py` | Existing renderer now composites sprite characters and renders animated scene frame sequences through the existing FFmpeg path. |
| `tests/test_stickman_sprite_rig.py` | Tests asset integrity, missing/corrupt assets, alpha, facing, idle determinism, walk/run/wave motion, sleeve duplication, cuff/hand/foot pivots and segment endpoint geometry. |
| `tests/test_stickman_render.py` | Tests sprite integration, animation-frame differences, image-sequence camera behavior and a real animated MP4 render/QC pass. |
| `.github/workflows/stickman-unit-tests.yml` | Retains a short-lived real MP4 proof artifact after the offline suite and compile check pass. |
| `scripts/stickman/README.md` | Documents the sprite-rig boundary, layering, animation and safety limits. |

No new runtime dependency was added. The existing schema, narration, caption, Piper audio, FFmpeg assembly and owner-approval/upload safeguards remain unchanged.

## Verification evidence

<badge color="success">295 tests passed</badge>

1. **Make Video offline validation:** [Run #48536985282](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48536985282) — 295 unittest tests passed, including `test_real_mp4_render_passes_stickman_quality_gate`; `python3 -m compileall -q scripts tests stickman_pipeline` passed. The workflow's production video and script-failed jobs were skipped for this push validation.
2. **Stickman unit workflow:** [Run #48536985571](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48536985571) — 295 pytest tests passed; `python -m compileall -q scripts/stickman` passed. The run uploaded artifact `stage48-render-proof` (artifact ID `16402080777`, 566,015 bytes; retained until 13 December 2026).
3. **FFprobe inspection of the downloaded proof MP4:**
   - Duration: 15.000 seconds
   - Video: H.264, 1080×1920, 30/1 fps, 450 frames
   - Audio: AAC
   - File size: 616,337 bytes
   - SHA-256: `349bb7688d54f60019d951d33217beb08427ceb2c5d60506e03606411156afd0`
4. **Visual frame review:** walking frames changed leg/forearm positions; waving frames changed the raised forearm; the torso sleeves, gloves and shoes remained attached without duplicate sleeve overlays.
5. **Asset integrity:** the loader verified the exact 14 expected PNGs, RGBA mode, manifest dimensions and SHA-256 hashes. Missing/corrupt sprite tests fail closed.

## Safety and scope boundaries

- No Wekoya or Pollinations API request was made; no key was accessed and no credits were spent.
- No Telegram message, YouTube upload, production dispatch, merge or deployment occurred.
- `main` was not changed. All implementation and documentation changes remain on `docs/stickman-completion-roadmap`.
- The render-proof MP4 is a technical test artifact, not an approved/published Short.
- Stage 4 remains **in progress**: Stage 4.2 still needs private owner verification of the GitHub Secret, and tasks 4.9–4.12 remain planned.
- This is a pivot-based sprite assembly and basic action preview. It does **not** complete Stage 5's full hierarchical skeletal rig/IK or Stage 6's reusable keyframe animation engine.

## Completion decision

Stage 4.8 meets its agreed acceptance criteria and is marked complete in the stage ledger. The full Stage 4 gate remains open until its remaining tasks and owner-only checks are complete.
