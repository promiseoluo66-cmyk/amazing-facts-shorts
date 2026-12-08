# Stage 1.3 — Engine V2 reuse assessment and integration proof

**Status:** Implementation committed; offline GitHub Actions verification started and must pass before this stage is marked fully verified.
**Audited production ref:** main (read-only)
**Implementation ref:** docs/stickman-completion-roadmap
**Scope:** Reuse mapping and a thin adapter only. No production workflow cutover, live API calls, upload or publishing.

## 1. Reuse decisions

| Existing component | Decision | Reason / boundary |
|---|---|---|
| scripts/pick_topic.py | Reuse and later extend | Already selects queued topics, uses Tavily research and starts script generation. Its current topic pool is science-oriented and cannot yet serve the two new niches without controlled changes. |
| scripts/research_facts.py | Reuse after contract review | Existing Tavily research path. Later work must retain source URLs/evidence and distinguish research from fact verification. |
| scripts/generate_script.py | Reuse as a provider/client foundation; extend schema and prompts | Existing Wekoya DeepSeek JSON generation, retries and validation. Its current output contract is 7–9 scenes and 85–125 words, so it is not yet the new ~45-second crime/history/psychology format. |
| scripts/factcheck.py + scripts/factcheck_gate.py | Reuse | Existing source-backed fail-closed fact-check gate. Extend only after tests prove the new claims and scene/dialogue contract. |
| scripts/voice.py | Preserve unchanged initially | Piper produces narration MP3 and word timing JSON consumed by the renderer. Edge-TTS is an evaluation candidate, not a replacement until timing and quality regression tests pass. |
| scripts/stickman/schema.py + scene.schema.json | Reuse and versioned extension | Existing strict scene schema. Add actions/props/rig fields only through explicit schema changes and tests. |
| scripts/stickman/validate.py | Reuse unchanged initially | Enforces schema, approved-script binding and narration/scene consistency. |
| scripts/stickman/scene_generate.py | Reuse and extend | Existing compact enum-based Wekoya scene planner. It must eventually express action/prop/character decisions without free-form executable instructions. |
| scripts/stickman/render.py | Keep as current renderer; extend or delegate after rig experiment | Existing Pillow/FFmpeg renderer creates deterministic 1080×1920, 30-FPS videos. It is not yet the requested clothed hierarchical sprite rig or proof of continuous skeletal animation. |
| scripts/stickman/qc.py | Reuse and extend | Existing fail-closed media checks. Add measurable movement, subtitle and audio-sync checks when those features are implemented. |
| scripts/stickman/pipeline.py | Sole authoritative Engine V2 render/QC orchestrator | It already performs validation → render → QC and writes the established quality report. Do not create a second renderer orchestrator. |
| scripts/youtube_upload.py + approval scripts/workflow | Reuse only behind existing owner approval | Current path validates exact pending job and uploads privately. No public auto-upload or bypass is authorised. |
| .github/workflows/graphify.yml | Preserve unchanged | Graphify is already integrated and outside this implementation. |

## 2. New package responsibility

The root-level stickman_pipeline/ package owns channel-level coordination only:
- local-time slot and niche selection;
- job manifest, idempotency and job state;
- adapters between research, script, assets, audio and animation;
- orchestration and handoff to existing production components;
- delivery handoff to existing approval controls.

It must not own another scene schema, renderer, media QC implementation, voice synthesizer or YouTube uploader.

## 3. Implemented adapter

Added stickman_pipeline/engine_v2.py.

Its run_engine_v2(...) function forwards the six existing input/output paths to scripts.stickman.pipeline.run_pipeline(...) and returns the existing result unchanged. It contains no rendering, validation or encoding implementation.

Added tests/test_stickman_pipeline_adapter.py with two offline unit tests:
1. Default paths are forwarded exactly and the original result object is returned.
2. Custom paths are forwarded unchanged.

The tests mock the authoritative Engine V2 function. They make no media, AI, TTS, Telegram or YouTube calls.

## 4. External technology decisions

- PySpine V2: leading isolated compatibility experiment for the missing hierarchical sprite rig. Not adopted yet. It must pass dependency, headless Pillow export, clothing attachment, draw-order, alpha and 30-FPS tests before integration.
- claude-stickman-shorts: algorithm reference for walk-cycle phase, stop easing, IK and prop interaction. Port only small Python-compatible algorithms if required; do not add Remotion/Node to production.
- stickman-video-director: adapt storyboard, contact/causal-action and visual QA practices; not a drop-in renderer.
- Stickman-Studio: no code copying until its actual license is verified.
- MoneyPrinterTurbo: study dependency and media reliability patterns; keep FFmpeg unless a demonstrated gap requires another tool.
- DeepSeek: keep the current Wekoya Bridge integration for now. Do not switch to direct DeepSeek API or assume a different free tier without a separate credential/cost/availability review.
- Pollinations: not integrated until endpoint, Seed-tier allowance, authentication, nologo support and terms are verified.
- Edge-TTS: not integrated; Piper remains authoritative until an alternative passes tests.
- MoviePy: not added; FFmpeg remains the only assembly path.

## 5. Tests and verification

The adapter tests are committed and the repository's Make video validation workflow was triggered by the test-file push. That workflow's validation job runs Python compilation, installs the Stickman dependencies and executes the complete offline unittest suite with FFmpeg available.

Do not mark Stage 1.3 fully verified until the Actions run concludes successfully. The run must not enter the manual video job on a push event. No live provider call, video dispatch, Telegram delivery, YouTube upload or publication is part of this test.

## 6. Explicitly not implemented in this stage

- two-niche story research and script contract;
- Pollinations client or generated assets;
- Edge-TTS;
- skeletal sprite rig and continuous character animation;
- three complete daily video runs;
- public upload.

These are separate implementation stages and require their own tests and approval gates.

## 7. Completion criteria

- [x] File-by-file reuse/change/add decisions recorded.
- [x] Dedicated package responsibility defined without duplicating Engine V2.
- [x] Thin Engine V2 adapter implemented.
- [x] Offline adapter regression tests added.
- [x] GitHub Actions offline regression workflow passes. Run #446: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48044939339
- [x] Existing production files and Graphify were not modified by this stage.
