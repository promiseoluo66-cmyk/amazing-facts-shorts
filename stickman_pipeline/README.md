# Stickman Pipeline

This is the dedicated top-level package boundary for the multi-niche Stickman production workflow.

## Ownership
- stickman_pipeline/ owns channel-level orchestration: niche/slot selection, job manifests, idempotency, stage coordination and adapters.
- scripts/stickman/ remains the authoritative Engine V2 implementation: scene schema, validation, scene generation, Pillow renderer, FFmpeg integration and media QC.
- Existing root scripts remain authoritative for topic discovery, research, script generation, fact-checking, Piper voice, approval records and YouTube upload.
- GitHub workflows remain thin entry points and must not reimplement business logic in YAML.

## Current integration
- engine_v2.py is a thin adapter that delegates to scripts.stickman.pipeline.run_pipeline.
- The adapter does not implement rendering, validation, encoding or media QC.
- tests/test_stickman_pipeline_adapter.py verifies default and custom path delegation offline.
- The existing Engine V2 output paths and quality-report contract remain authoritative.

## Non-duplication and safety rules
1. Do not create another renderer, scene schema, validator, media quality gate, audio engine or YouTube uploader here.
2. Do not move working code out of scripts/stickman/ during initial integration.
3. Keep scripts/stickman/pipeline.py as the sole authoritative render/QC orchestrator.
4. Keep legacy scripts/render.py isolated; it is not the Stickman renderer.
5. Preserve Graphify, existing approval/private-upload safeguards and output paths.
6. Live provider calls remain approval-gated; offline tests mock providers.
7. This package does not enable public auto-upload.

## Planned orderly layout

```text
stickman_pipeline/
├── __init__.py
├── README.md
├── engine_v2.py
├── config/       # slot/niche configuration and validated settings
├── jobs/         # job manifest, IDs, idempotency and state
├── research/     # research adapter and source-evidence handoff
├── scripting/    # approved script contract adapter
├── assets/       # provider-neutral asset manifest/cache interface
├── audio/        # voice-provider adapter; preserve Piper contract
├── animation/    # action-to-scene/rig handoff; delegate rendering
├── assembly/     # orchestration adapter; delegate encoding
├── quality/      # cross-stage checks; delegate media QC
└── delivery/     # approval handoff only
```

Subdirectories are created only when their first tested implementation is added; do not create empty placeholder directories. The Engine V2 package is not nested or duplicated here.

## Status
Stage 1.2 established the package boundary. Stage 1.3 added the first Engine V2 delegation adapter and offline regression tests; see ../docs/stickman-stage-1.3-reuse-assessment.md. The wider multi-niche workflow and three-daily-video automation are not yet implemented.
