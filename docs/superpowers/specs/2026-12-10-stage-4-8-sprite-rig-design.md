# Stage 4.8 — Sprite rig and animation design

## Intent
Integrate the 14 Stage 4.7 transparent mascot body-part PNGs into the existing Stickman Engine V2 renderer so scenes use the approved clothed cartoon mascot rather than the renderer's procedural line-only character. Add deterministic 30-fps articulation for walking, running and waving while retaining the current scene-plan contract and MP4 quality gate.

## Goals
- Load and verify the exact 14 files listed by the Stage 4.7 manifest.
- Assemble head, torso, bilateral arms, hands, legs and feet into one articulated mascot using Pillow RGBA compositing.
- Keep scene-plan coordinates, scale, facing, pose and action as the controlling inputs.
- Produce visible frame-to-frame limb motion for walk/run/wave actions at the existing 30-fps output rate.
- Preserve the existing 1080×1920 H.264/AAC pipeline, narration timing, captions and fail-closed quality checks.
- Add offline unit and real-MP4 integration tests; update documentation and the Stage 4.8 task ledger only after CI evidence.

## Non-goals
- No new rendering engine, schema version, AI image generation, provider/API call, new paid dependency, or change to approved script/narration.
- No change to YouTube publishing, Telegram approval, daily scheduling, main branch, Graphify workflow or production routing.
- No new character artwork; use only the approved Stage 4.7 sprites.

## Constraints
- Target branch: docs/stickman-completion-roadmap.
- Runtime: existing Python 3.12, Pillow and FFmpeg stack; no new runtime dependency.
- Output: 1080×1920, 30 fps, H.264/AAC, 15–59.5 seconds.
- Preserve scene schema version 1 and all existing validation/approval safeguards.
- If sprite files or manifest validation fail, fail closed with a useful renderer error; do not silently render a different character.

## Approaches considered
1. **Pillow sprite rig inside the current renderer (selected):** reuses the existing scene model, Pillow dependency and FFmpeg output pipeline; deterministic and offline. It requires explicit joint anchors and careful tests.
2. Add a separate animation engine/library: rejected because it adds dependency and integration risk, duplicates existing rendering responsibilities and is unnecessary for a 14-part 2D rig.
3. Keep the procedural stick figure and merely package sprites: rejected because it does not integrate the Stage 4.7 artwork or satisfy the visual acceptance goal.

## Architecture
A new scripts/stickman/sprite_rig.py owns asset-manifest validation, sprite loading, pivot-aware layer placement and pose animation. scripts/stickman/render.py calls this module for character layers and feeds generated animation frames through the existing FFmpeg scene pipeline. Existing scene validation, caption sourcing, audio timing and QC remain authoritative.

## Acceptance
- All 14 expected sprite assets are loaded as non-empty RGBA PNGs and match manifest hashes.
- A composed character layer contains visible non-transparent pixels within the scene canvas.
- Walking and waving produce different frame images at different frame indices; idle remains deterministic.
- Facing left/right and scale are respected; missing/corrupt assets fail closed.
- A real 15-second test MP4 passes the existing technical quality gate at 1080×1920 and 30 fps with narration audio.
- Complete repository tests and compile checks pass in GitHub Actions.
