# Stickman Pipeline

This is the dedicated top-level package boundary for the multi-niche Stickman channel workflow. It coordinates jobs; it is not a second rendering engine.

## Ownership
- stickman_pipeline/ owns channel-level orchestration: niche/slot selection, job manifests, idempotency, stage coordination and thin adapters.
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
stickman_pipeline/                 # channel-level coordinator only
├── __init__.py
├── README.md
├── implementation_plan.json       # dependency-ordered build plan
├── engine_v2.py                   # tested adapter to existing Engine V2
├── config/                         # future: timezone/slot/niche configuration
├── jobs/                           # future: manifest, IDs, idempotency and state
├── adapters/                       # future: thin adapters to existing root scripts
└── orchestrator.py                 # future: one channel-level job coordinator

scripts/stickman/                   # authoritative video engine
├── schema.py / scene.schema.json
├── scene_generate.py / validate.py
├── character/                      # future: rig and clothing attachments
├── animation/                      # future: keyframes, IK and motion
├── environment/                    # future: layers, props and interactions
├── assets/                          # future: provider client and asset validation
├── render.py                        # existing Pillow/FFmpeg renderer
├── qc.py                            # existing media quality gate
└── pipeline.py                      # sole Engine V2 render/QC orchestrator

assets/stickman/                    # reusable original character/art assets
output/stickman/jobs/<job_id>/      # generated job-specific files
 tests/                              # offline contract and regression tests
```

Only create a future subdirectory when its first tested implementation is ready. Do not add duplicate research, voice, renderer, QC or upload implementations under stickman_pipeline/. Keep the existing root scripts and approval workflow as owners of those functions.

## Status
Stage 1.2 established the package boundary. Stage 1.3 added the Engine V2 delegation adapter and offline tests; see ../docs/stickman-stage-1.3-reuse-assessment.md. Stage 1.5 added the dependency-ordered plan and architecture contract tests. The wider multi-niche workflow and three-daily-video automation are not yet implemented.
