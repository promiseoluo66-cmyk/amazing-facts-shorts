# Stickman Engine — Stage 3 and Stage 4 Implementation Plan

Branch: `scene-generation-v2`

Scope: complete deterministic 2D graphics/rendering and the offline quality/integration path. This plan does not authorize a live model call, production routing change, merge to `main`, Telegram delivery, or YouTube publishing.

## Stage 3 — Graphics and rendering

- [x] Render 2D scenes with Pillow drawing primitives and 2× supersampling.
- [x] Draw stickman characters, expressions, props, connectors, preset backgrounds and approved-script caption panels.
- [x] Use the deterministic layout geometry already produced by `scene_generate.py`.
- [x] Match approved script scene text to Piper word timings.
- [x] Preserve inter-scene pauses and align the final scene to the end of the narration.
- [x] Add allow-listed static, zoom and pan camera presets plus deterministic motion treatments.
- [x] Encode vertical 1080×1920, 30 fps H.264 MP4 with the existing narration as AAC.
- [x] Keep the approved script and voice files read-only; write the MP4 through a temporary file and replace only after successful encoding.

Main implementation: `scripts/stickman/render.py`.

## Stage 4 — Quality assurance and integration

- [x] Add a single offline orchestration entry point: validation → render → quality gate.
- [x] Write a fail report if validation or rendering fails; never mark a failed render as passing.
- [x] Check video duration, dimensions, frame rate, H.264/AAC streams and black-frame segments.
- [x] Add tests for word timing order, pauses, audio bounds, fixed output profile, rendering, QC failure cases and pipeline failure behavior.
- [x] Add a real FFmpeg integration test that creates temporary script/scene/audio fixtures, renders an MP4 and passes it through the quality gate.
- [x] Keep the existing Make video validation job compatible without enabling its video job.
- [x] Keep the dedicated Stickman test workflow offline-only; no model provider requests.

Main implementation: `scripts/stickman/pipeline.py`, `scripts/stickman/qc.py`, `tests/test_stickman_*.py`.

## Output contract

- `output/video/final.mp4`
- `output/script.json` — unchanged approved script
- `output/quality.json` — `verdict: "pass"` only after all required checks succeed

## Explicit exclusions

- No live GonkaRouter/DeepSeek/GLM request.
- No MiniMax reintroduction.
- No production engine routing changes; Stock-footage Engine 1 remains the default.
- No production workflow dispatch, Telegram delivery, YouTube upload, or merge to `main`.
- A technical pass does not replace owner review of the rendered video.

## Verification results

- GitHub Actions run [#46724611366](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/46724611366): 105 tests passed.
- That run installed FFmpeg and executed the real MP4 render → quality-gate integration test; it was not skipped.
- `python -m compileall -q scripts/stickman` passed.
- The Make video push-validation run [#46724611415](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/46724611415) passed; its separate video job was skipped as required for a push event.
- No AI/API request, model credit, production dispatch, Telegram delivery or YouTube upload occurred.

## Stage 5 — Final regression and release-readiness review

- [x] Re-review production routing and confirm `stock_footage` remains the default.
- [x] Confirm the normal production workflow only runs its validation job on push; its video job remains manual-dispatch-only. The validation job is now read-only (`contents: read`) and installs FFmpeg/fonts so the real integration test is not silently skipped.
- [x] Confirm model requests remain separate manual-only workflows and the live V2 test workflow is absent.
- [x] Confirm the model allowlist contains DeepSeek and GLM only; reject the retired MiniMax model before any network call.
- [x] Remove the byte-for-byte duplicate scene-benchmark workflow; retain `.github/workflows/stickman-scene-benchmark.yml`.
- [x] Compare branch history with `main` and the original `stickman-engine` branch; both are divergent, so no merge or rebase is performed.
- [x] Fix a narration integrity gap: reject extra Piper word timings beyond the exact approved script.
- [x] Add a regression test for trailing unapproved Piper words.
- [x] Run the complete offline test suite on the Stage 5 code revision: **106 tests passed** (run #46726450447; the real-media test was skipped there because FFmpeg was absent).
- [x] Python syntax/compile validation passed on the Stage 5 code revision (run #46727112660, step `Check Python syntax`).
- [x] Fresh final-code FFmpeg integration verified in [run #46727112660](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/46727112660): FFmpeg/fonts installed; `test_real_mp4_render_passes_stickman_quality_gate` ran and passed; **106 tests passed, zero skipped**.

Stage 5 remains offline-only. No model request, credit spend, production routing change, merge, Telegram delivery or YouTube upload occurred as part of this review.
