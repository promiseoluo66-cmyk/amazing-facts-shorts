# Scene Generation V2 — Design

**Status:** Approved for implementation on 2026-12-01.

## Intent
Generate useful, varied Stickman Engine visuals without asking a model to produce the full verbose renderer schema. Reduce prompt and completion size while keeping the model responsible for creative visual choices.

## Chosen approach
The AI returns one compact decision per approved script scene: background, layout, camera, motion, whether a character appears, character pose/expression, up to three approved prop types, and up to two connector types. It receives only each scene's approved narration sentence and visual hint plus a compact enum-only decision schema.

Python validates those decisions, assigns all coordinates/scales/facing and connector endpoints deterministically, and expands them into the existing version-1 production scene format. The existing production validator remains the final authority for schema validity, exact scene order, and approved-script SHA-256 binding.

## Goals
- Keep AI in control of the visual concept and composition choices.
- Reduce output size by returning compact decisions, not full scene objects.
- Keep script wording, narration and factual content immutable.
- Reject unknown fields, enum values, missing/reordered scenes and empty visuals.
- Make one bounded request with no retries; never spend credits in offline tests.
- Write a scene-plan file only after the complete plan passes production validation.

## Non-goals
- Selecting a winning AI model.
- Making a live model call during implementation or unit testing.
- Rendering video, changing Engine 1, changing production routing, Telegram delivery or publishing.

## Safety and limits
Use the approved Wekoya Bridge endpoint and allow-listed Wekoya models. Maximum completion allowance is 1,200 tokens per request; timeout is 60 seconds; response body is capped at 64 KiB. The `WEKOYA_API_KEY` is read only from the environment. Raw model output and credentials are never included in reports. One request only; no retries.

## Alternatives considered
1. Full schema generation: rejected because previous runs showed high token use, truncation and invalid JSON.
2. Multiple full-scene batches: rejected because each request repeats schema/prompt overhead and still asks the model to emit verbose geometry.
3. Compact creative decisions plus deterministic Python expansion: selected because it preserves AI creative direction while making output small, predictable and fully testable offline.

## Implementation decisions
Python derives allowed enum values from the existing version-1 schema. It supplies fixed coordinate presets for each layout, character placement, prop scales and connector endpoints. The resulting plan must pass `validate_scene_plan`; that validator and the approved script are not weakened or modified.
