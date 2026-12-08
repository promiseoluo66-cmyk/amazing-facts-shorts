# Stickman Pipeline

This is the dedicated top-level package boundary for the new multi-niche Stickman production workflow.

## Ownership
- stickman_pipeline/ owns future channel-level orchestration: niche/slot selection, job manifests, stage coordination and adapters.
- scripts/stickman/ remains the authoritative Engine V2 implementation: scene schema, validation, scene generation, Pillow renderer, FFmpeg integration and media QC.
- Existing root scripts remain authoritative for topic discovery, research, script generation, fact-checking, Piper voice, approval records and YouTube upload.
- GitHub workflows remain thin entry points and must not reimplement business logic in YAML.

## Non-duplication rules
1. Do not create another renderer, scene schema, validator, media quality gate, audio engine or YouTube uploader here.
2. Do not move working code out of scripts/stickman/ during initial integration.
3. Call Engine V2 through its supported CLI/module interface until a tested adapter is justified.
4. Keep legacy scripts/render.py isolated; it is not the Stickman renderer.
5. Preserve Graphify, existing approval/private-upload safeguards and output paths.
6. Live provider calls remain approval-gated; offline tests mock providers.
7. This package does not enable public auto-upload.

## Planned orderly layout

stickman_pipeline/
- __init__.py — package marker and public package identity
- README.md — ownership, architecture and integration rules
- config/ — slot/niche configuration and validated settings
- jobs/ — job manifest, IDs, idempotency and state
- research/ — research adapter and source-evidence handoff
- scripting/ — approved script contract adapter
- assets/ — provider-neutral asset manifest/cache interface
- audio/ — voice-provider adapter; preserve Piper contract
- animation/ — action-to-scene/rig handoff; delegate rendering to Engine V2
- assembly/ — orchestration adapter; delegate encoding to FFmpeg/Engine V2
- quality/ — cross-stage checks; delegate media QC to Engine V2
- delivery/ — approval handoff only; delegate upload to existing safeguards

Subdirectories are created only when their first tested implementation is added; do not create empty placeholder directories. The Engine V2 package is not nested or duplicated here.

## Current status
Stage 1.2 is an inventory and boundary-definition task. This README establishes ownership and layout; it does not claim future modules or three-daily-video automation are implemented.
