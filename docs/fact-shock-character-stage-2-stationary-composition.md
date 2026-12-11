# Fact Shock Character — Stage 2 Stationary Composition

**Status: COMPLETE — stationary character composition visually accepted.**  
**Branch:** `experiment/remotion-walk-cycle`  
**Stage 1 reference:** `docs/fact-shock-character-stage-1-inspection.md`

## Goal

Assemble the approved 14-part Fact Shock mascot into one full-body, motionless character image before attempting another walk-cycle render.

## Implementation

- Reused the existing `scripts/stickman/sprite_rig.py` renderer. No second renderer or replacement rig was created.
- Added `scripts/stickman/render_stage2_stationary.py` to render a deterministic idle pose at 1080 × 1920.
- Added `tests/test_stage2_stationary_character.py` to verify the transparent PNG and review PNG are created, have the required dimensions/modes, contain non-empty character pixels and keep the character inside the canvas.
- Added `.github/workflows/stage2-stationary-character.yml` to run the Stage 2 preview test, the existing sprite-rig tests, Python compile checks, render the two PNGs and upload the previews as a short-lived artifact.
- Preserved all 14 original sprite files and their manifest. No Pollinations, Wekoya, TTS, Telegram, YouTube, or paid service was called.

## Visual acceptance

The generated 1080 × 1920 review PNG was opened and inspected at full size and enlarged around the joints.

- The head, hoodie torso, both forearms/gloves, trousers, lower legs and sneakers are all visible in one complete standing composition.
- The hoodie already contains both sleeves; separate upper-arm sprite overlays are not drawn.
- Forearms begin at the measured hoodie cuff anchors; hands are attached at the existing source-art wrist pivots.
- Upper and lower leg sections and shoes are assembled using the existing measured pivots.
- The black triangular area below the face is the original hoodie hood opening artwork, not transparent canvas.
- The character is fully inside the canvas with margin; no sprite is clipped.
- This is a stationary still, not an animation acceptance. It does not prove movement quality or solve facial blinking/lip-sync.

## Verification

**GitHub Actions:** [Stage 2 stationary mascot composition run #5](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48686309549)

- Stage 2 composition test plus existing sprite-rig tests: **13 passed**.
- Python compile check: `python -m compileall -q scripts/stickman` passed.
- Render command: `PYTHONPATH=. python scripts/stickman/render_stage2_stationary.py --output-dir output/stage2` passed.
- Both PNGs uploaded successfully as artifact `fact-shock-stage2-stationary-preview`.
- Artifact ID: `16474705681`.
- Artifact SHA-256: `580179c41e78a8b93a0664919d46014a2a3c295818fe266eceb4e9dfef6055d1`.
- Transparent character PNG SHA-256: `77294783e72bb22cb27681f129069f3ccb84de30f31e07272f93a1ea6716549a`.
- Review PNG SHA-256: `af628c724caab36cc8816c4b1e0bff1f23e37f3a0905b074a7867f55581cd779`.
- The existing sprite-rig tests emit two Pillow `Image.getdata()` deprecation warnings; they passed and are unrelated to this Stage 2 change.

## Output files

- `output/stage2/fact-shock-stage2-character.png` — transparent RGBA character.
- `output/stage2/fact-shock-stage2-review.png` — light-background RGB review image.

The GitHub Actions artifact is retained for seven days from 11 December 2026.

## Scope boundary

Stage 2 proves only the static assembly. It does not change the production renderer, Remotion walking code, asset art, scene schema, animation engine, or main branch. No merge, deployment, publication, upload, or production dispatch occurred.

**Stage 2 is complete.** Next is Stage 3: verify and refine joint locations with a visible joint map, then test one arm and one leg at a time before building a full walk cycle.
