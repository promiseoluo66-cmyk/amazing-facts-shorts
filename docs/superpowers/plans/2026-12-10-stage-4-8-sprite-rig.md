# Stage 4.8 Sprite Rig and Animation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Integrate the 14 approved Stage 4.7 sprite PNGs into the existing Stickman Engine V2 renderer and produce deterministic articulated motion at 30 fps.

**Architecture:** Add a focused Pillow-based sprite rig that validates the asset manifest, assembles all 14 parts around explicit pivots, and renders action-dependent poses. Integrate it into `scripts/stickman/render.py` and the existing FFmpeg path without changing scene schema, narration, captions, or publishing safeguards.

**Tech Stack:** Python 3.12, Pillow, FFmpeg/FFprobe, pytest.

**Spec:** `docs/superpowers/specs/2026-12-10-stage-4-8-sprite-rig-design.md`

## Global Constraints
- Target branch: `docs/stickman-completion-roadmap`.
- Output remains 1080×1920, 30 fps, H.264/AAC, 15–59.5 seconds.
- Use existing Pillow and FFmpeg dependencies; add no paid service or new runtime dependency.
- Preserve scene schema version 1, approved script binding, narration timing, captions, QC and upload approval safeguards.
- Do not change `main`, production routing, Graphify workflow, Telegram or YouTube behavior.
- Missing/corrupt required sprite assets fail closed; do not silently substitute procedural line art.

## Review Focus
- Missing one sprite or a malformed manifest must fail before any output video is replaced.
- A corrupt PNG or mismatched checksum must fail with a sprite-specific diagnostic.
- Left-facing characters must remain correctly oriented and bilateral parts must not be swapped.
- Walking/waving frames must visibly change without altering the approved narration or scene coordinates.
- Scenes without characters and existing prop/caption layering must remain unchanged.

---

### Task 1: Verified sprite loader and articulated rig

**Files:**
- Create: `scripts/stickman/sprite_rig.py`
- Test: `tests/test_stickman_sprite_rig.py`
- Read: `assets/stickman/characters/fact-shock-mascot-v1/asset-manifest.json`

**Interfaces:**
- Produces `load_sprite_parts(asset_dir: Path | None = None) -> dict[str, Image.Image]`.
- Produces `render_character_layer(character: Mapping[str, object], width: int, height: int, frame_index: int = 0, fps: int = 30, asset_dir: Path | None = None) -> Image.Image`, returning a transparent RGBA layer.
- Uses the exact 14 manifest entries and their SHA-256 values; no network or provider access.

- [ ] Write tests for loading all 14 RGBA assets, checksum mismatch/missing-file failure, transparent composed layer, scale/facing behavior and deterministic idle frame.
- [ ] Run the new test module and verify it fails because the rig module is absent.
- [ ] Implement manifest/hash validation and pivot-aware Pillow composition with named joint anchors.
- [ ] Add deterministic walk/run leg and counter-swinging arm cycles plus a waving arm cycle driven only by frame index and fps.
- [ ] Run the new test module and the existing sprite-atlas tests.

### Task 2: Integrate the rig into Engine V2 rendering

**Files:**
- Modify: `scripts/stickman/render.py`
- Modify: `tests/test_stickman_render.py`

**Interfaces:**
- Keep `render_scene_image(scene, script_scene, width=WIDTH, height=HEIGHT)` backward-compatible for static scene previews.
- Add a frame-aware internal scene-rendering path used by `render_video`; it composites the sprite layer at each output frame for animated character actions.
- Preserve current props/connectors/caption layer order and scene-plan validation.

- [ ] Add tests proving the renderer uses the approved sprite rig and that walk/wave frames differ while static/character-free scenes remain stable.
- [ ] Run the focused renderer tests and verify the new integration assertions fail first.
- [ ] Integrate the rig into the existing renderer and generate 30-fps animation frames only for scenes containing characters.
- [ ] Keep FFmpeg camera presets, audio muxing and temporary-output replacement behavior intact.
- [ ] Run renderer and pipeline tests, including the real FFmpeg integration test.

### Task 3: Acceptance audit, docs and ledger

**Files:**
- Modify: `scripts/stickman/README.md`
- Create: `docs/stickman-stage-4.8-sprite-integration.md`
- Create: `docs/stickman-stage-4.8-task-ledger.md`
- Modify: `tests/test_stickman_task_ledger.py` only if its documented-stage contract requires it.

- [ ] Run `python -m pytest -q` in the existing Stickman CI workflow with FFmpeg installed.
- [ ] Run `python -m compileall -q scripts/stickman`.
- [ ] Verify the real MP4's width, height, frame rate, codecs, duration, audio and black-frame gate.
- [ ] Verify the 14 source asset hashes still match the Stage 4.7 manifest and the source atlas remains unchanged.
- [ ] Update documentation and mark each ledger item complete only when its corresponding evidence exists.
- [ ] Perform a final diff/review pass; leave the branch unmerged and do not deploy or publish.

## Completion contract
Stage 4.8 is complete only when all tasks above have evidence, the full repository test suite and compile check pass, the real MP4 passes QC, and the documentation/task ledger accurately record the verified results.
