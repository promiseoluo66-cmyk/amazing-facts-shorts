# Fact Shock Character — Stage 2 Stationary Assembly

**Status: RENDER AND VISUAL ACCEPTANCE PENDING**  
**Branch:** `experiment/remotion-walk-cycle`  
**Reference implementation:** `scripts/stickman/sprite_rig.py`  
**Asset set:** `fact-shock-mascot-v1`

## Scope

Stage 2 assembles one motionless full-body character using the existing, manifest-verified Pillow rig. It does not edit sprite art, change production code, introduce Remotion, or start a walking animation.

## Implementation added

- `scripts/stickman/render_stationary_character.py` renders a 1080 × 1920 transparent PNG and a neutral-background RGB review preview.
- The render uses all 14 manifest-verified sprite assets through `load_sprite_parts()`.
- The character uses `action=idle`, `facing=right`, center placement and a 1.0 scale.
- The script rejects an empty render or a character clipped by the canvas.
- `.github/workflows/stage-2-stationary-character.yml` runs the existing sprite-rig unit suite, generates both PNGs, validates format/dimensions/alpha, and uploads the review artifact.
- The existing visible Actions entry `Remotion walk-cycle experiment` has been repurposed on this branch as a manual Stage 2 proof workflow, so the user can launch it without adding anything to the production branch.
- Both Stage 2 workflows are manual-only; no automatic push trigger remains.

## Assembly rules

- Draw both legs first, behind the torso.
- Draw the torso once; its two blue sleeves are already part of `torso.png`.
- Do not overlay either `upper_arm_*.png` on the torso.
- Draw the head after the torso.
- Draw forearms from the measured hoodie cuff pivots, then attach gloves at their side-specific wrist pivots.
- Attach shoes at the side-specific ankle pivots.
- Preserve transparent RGBA master output; the review preview uses a neutral background only.

## Acceptance checklist

- [ ] Existing sprite-rig regression suite passes in GitHub Actions.
- [ ] Transparent master PNG is 1080 × 1920 RGBA and non-empty.
- [ ] Preview PNG is 1080 × 1920 RGB and non-empty.
- [ ] Character is not clipped.
- [ ] Human visual review confirms no detached hands, visible wrist gaps, duplicated sleeves, floating feet, missing parts, or obvious leg/torso gaps.
- [ ] The exact reviewed artifact is recorded.
- [ ] Workflow is restored to manual-only after validation.

**Do not mark Stage 2 complete until the rendered artifact has been visually inspected and accepted.**
