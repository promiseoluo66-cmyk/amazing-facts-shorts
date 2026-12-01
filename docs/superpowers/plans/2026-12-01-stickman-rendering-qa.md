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

- GitHub Actions run [#46724611366](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/46724611366): **105 tests passed**.
- The run installed FFmpeg and executed the real MP4 render → quality-gate integration test; it was not skipped.
- `python -m compileall -q scripts/stickman` passed.
- The Make video push-validation run [#46724611415](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/46724611415) passed; its separate video job was skipped as required for a push event.
- No AI/API request, model credit, production dispatch, Telegram delivery or YouTube upload occurred.
