# Stickman Video-Generation Input Contract

## Purpose

This document records the complete input boundary between the scene-planning model and the deterministic Stickman renderer. It is intended to prevent a malformed optional visual choice from stopping an otherwise valid video, while keeping script identity, scene order, and production safety checks strict.

## What the scene model may choose

The compact decision schema is generated directly from `scripts/stickman/scene.schema.json`, so the production schema remains the single source of truth. The model chooses only:

- Background, layout, camera preset, and motion preset.
- Whether to show the stickman, its pose, and its facial expression.
- Up to three supported prop kinds.
- Up to two connector kinds; Python reduces these to the number of valid links available between props.

The accepted values are not free-form text. They are exact enumerations copied from the production scene schema.

## What the model must not construct

The model does not construct body geometry. Python positions every actor and prop and supplies their scale, facing, connector endpoints, and colors. The renderer creates the head, body, eyes, nose, mouth, arm segments, and leg segments from the approved pose and expression. In this V2 renderer, hands, fingers, and feet are not separate visual primitives. They are not generated as independent model fields.

Known optional anatomy-only fields such as `hands`, `arms`, `legs`, `feet`, `head`, `eyes`, and `mouth` are discarded before validation because they are not part of the model contract. The validated pose still determines the rendered arm and leg segments, and the expression determines the face. Unsupported separate hand/foot descriptions do not control or alter the rendered stick figure. Any other unexpected field remains an error. Adding dedicated hand or foot artwork in a later version must update the production schema, renderer, and exhaustive render tests together.

## Recovery and fail-closed rules

- Unknown optional enum values use deterministic safe defaults: paper background, centered layout, static camera, no extra motion, explaining pose, and neutral expression.
- Invalid optional prop and connector entries are filtered. Duplicate choices and excess counts are removed within the schema limits.
- A scene with no remaining visual object is given its deterministic stickman actor so it is not blank.
- Missing, duplicated, or reordered scene indexes are rejected. The system never guesses which approved narration sentence a scene belongs to.
- Scene count, JSON structure, unknown fields, coordinate ranges, numeric limits, and the approved-script SHA-256 binding remain strictly validated.
- Any scene plan that still violates the production contract is rejected before the renderer starts.

## Video-rendering checks

The renderer validates the scene plan against the production schema, matches every approved script word to the Piper word-timing file in exact order, checks timing monotonicity and audio duration, and creates the vertical video at 1080x1920 and 30 fps.

The final technical quality gate checks that the encoded video is readable, 1080x1920, 30 fps, H.264 with AAC audio, between 15 and 59.5 seconds, has no detected black segments, and has audio/video duration within the existing tolerance. A failed check prevents approval delivery and upload eligibility.

## Offline regression coverage

The Stickman tests exercise every production enum value for scene backgrounds, layouts, camera and motion presets, character poses, expressions and facing directions, prop kinds, connector kinds and colors. They also test bounded generated geometry, invalid model values, unexpected fields, unsupported anatomy extras, narration-to-word timing, actual MP4 rendering, and the final quality gate.

These tests use mocked model responses or local synthetic media. They do not call Wekoya or spend model-provider credits.

## Limits

This contract is designed to stop the specific class of schema mismatch seen in the recent run and to catch unsupported video inputs before rendering. It cannot guarantee that a third-party model service, GitHub runner, FFmpeg process, or external dependency will never fail. Those failures must remain visible and fail closed; they must not create an approval record or trigger a YouTube upload.
