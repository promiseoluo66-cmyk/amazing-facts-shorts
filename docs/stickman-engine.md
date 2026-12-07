# Stickman Explainer Engine — Draft Architecture

Status: Stickman Engine V2 scene planning, deterministic rendering, and offline quality integration are implemented. The production workflow is wired to use Wekoya scene generation and the Stickman renderer on `integrate/stickman-production-default`. The Pixabay path is paused in this proposed cutover. PR review/merge and one owner-approved end-to-end render are still required before calling production verified.

## 1. Purpose

Use Stickman Engine V2 as the production video renderer. The old stock-footage/Pixabay path is retained as legacy code but paused; the active production workflow does not call it.

Both engines share the existing topic queue, source research, approved script, fact-check gate, and Piper narration. Engine 2 turns visual scene instructions into clean 2D stickman explainer scenes rather than searching for stock clips.

Initial output target:
- 1080 × 1920 vertical video
- 30 frames per second
- H.264 MP4 with the existing narration audio
- Existing Shorts duration window: 15–59.5 seconds

The first version does not add landscape output.

## 2. Existing pipeline findings

The current repository provides these reusable stages:

1. `scripts/pick_topic.py` selects a topic from `data/topics.json`, researches it through Tavily, and passes source material to the Script generator workflow.
2. `.github/workflows/script-generator.yml` runs `scripts/generate_script.py`, which writes `output/script.json` and `output/facts.txt`.
3. `scripts/factcheck.py` and `scripts/factcheck_gate.py` check the supplied sources and require scene text to match the narration exactly.
4. `scripts/voice.py` creates `output/voice/narration.mp3` and `output/voice/words.json`. The word file contains approximate word start/end timings and separately flags the spoken CTA.
5. The production workflow runs `scripts/stickman/scene_generate.py` after fact-checking and narration, then `scripts/stickman/pipeline.py` to validate the scene plan, render the MP4, and run the quality gate. The old `scripts/make_gate.sh` / `scripts/footage.py` path is not invoked.
6. `scripts/approval_prepare.py` expects the final MP4, script JSON, and a passing quality JSON. The separate Telegram approval workflow checks out `main` and uploads privately only after owner approval.

Important integration constraint: `scripts/render.py` is a top-level executable script, not a safe importable renderer. It expects stock-footage files. Engine 2 must have its own renderer and quality checker and must not call the stock footage gate.

## 3. Routing design

Use one shared topic queue and one routing decision per selected topic. Do not create a second topic feed.

Configuration will live in `data/engine_routing.json` and support:
- `fixed`: select the configured engine for each topic.
- `alternate`: alternate between the two engines for successive used topics.
- `default_engine`: is set to `json_animation` for the Stickman production cutover.

Valid engine names:
- `stock_footage` (paused legacy path)
- `json_animation`

The selected engine must travel with the topic's existing pick context and script/video workflow inputs. Missing or invalid routing data must fall back safely to the stock engine, never silently switch production to Engine 2. Engine 2 remains opt-in until the owner changes the routing setting.

## 4. Engine 2 data flow

Engine 2 receives:
- `output/script.json`: approved title, narration, scenes and factual/script metadata.
- `output/voice/narration.mp3`: final Piper narration.
- `output/voice/words.json`: timing reference for scene placement and captions.
- A separate visual-scene JSON document generated from the approved script.

The visual-scene document may describe only permitted visual elements: stickman characters and poses, facial expressions, simple props, shapes, labels, diagrams, arrows, backgrounds and scene transitions.

It must not rewrite, summarise, extend or replace approved narration or factual claims. The script and Piper timing files remain authoritative. Scene JSON must be validated against a strict schema; no arbitrary Python, shell, HTML or executable instructions may be accepted.

The renderer should use Python with Pillow drawing primitives and supersampling for smooth vector-like graphics. FFmpeg will assemble the timed frames/scenes, attach the existing narration, and encode the MP4. Avoid adding a large graphics stack unless a tested requirement justifies it.

## 5. Wekoya Bridge model evaluation

The repository's current DeepSeek and Stickman model calls use the OpenAI-compatible Wekoya Bridge endpoint:

`https://wekoya-api.wekoya.tech/v1/chat/completions`

Use the `WEKOYA_API_KEY` GitHub Actions secret. Never print, store in artifacts, or commit the key.

The model evaluation is a manual-only diagnostic and will make exactly one controlled test request per candidate model:
- DeepSeek: `deepseek-v4.1-flash`.
- Inkling: `inkling-2-mini` (the second currently allow-listed Wekoya candidate).


The diagnostic will record model acceptance, HTTP outcome, latency, response validity and token-usage metadata when supplied. It will redact credentials and avoid saving raw sensitive response data. No model will be declared the winner before measured results are reviewed. Do not add Groq to Engine 2.

## 6. Output contract

Engine 2 must write the same handoff files as Engine 1:

- `output/video/final.mp4`
- `output/script.json` (the existing approved script, unchanged)
- `output/quality.json` with `verdict: "pass"` only after every required technical check succeeds.

The quality report should include technical duration, dimensions, frame rate, codecs, audio presence, and clear reasons for any failure. Missing files, invalid scene JSON, render errors, invalid media, blank frames, audio problems, or duration mismatch must fail closed.

Engine 2 must not mark a video as passing merely because rendering completed. Automated checks cover technical correctness; the owner still reviews the actual video before any upload.

## 7. Workflow and safety boundaries

- New Engine 2 workflows are manual-dispatch only during development.
- Model comparison is manual-dispatch only and must not create a production video.
- Engine 2 must not send Telegram delivery messages or trigger YouTube uploads during branch testing.
- Use a shared video-production concurrency group for workflows that write to the common `output/` paths.
- Do not invoke the paused Pixabay footage workflow or silently fall back to stock footage.
- Do not reintroduce Groq or Gonka.
- Draft branch tests must stop before the live approval workflow. The current approval workflow checks out `main`; reuse the existing private-upload approval path only after the new engine is reviewed and merged into `main`.
- No merge, production dispatch, public-repository change, billing activation, message sending or publishing is authorised by this design document.

## 8. Implemented Engine 2 files

- `scripts/stickman/schema.py` and `scene.schema.json`: strict visual scene contract.
- `scripts/stickman/validate.py`: fail-closed scene-plan validation and SHA-256 binding to the approved script.
- `scripts/stickman/scene_generate.py`: compact AI visual-decision generation; live calls remain separately approved.
- `scripts/stickman/model_test.py` and `scene_benchmark.py`: manual-only model diagnostics.
- `scripts/stickman/render.py`: deterministic Pillow graphics, scene timing, FFmpeg camera effects and H.264 encoding.
- `scripts/stickman/qc.py`: fail-closed media inspection and quality report.
- `scripts/stickman/pipeline.py`: validation → render → quality orchestration.
- `tests/test_stickman_*.py`: schema, validation, generation, rendering, media QC and pipeline regression tests.

The current renderer keeps its graphics primitives in `render.py`; separate character/prop/template modules are not required for this first working version. Engine 1's `scripts/render.py` remains untouched.

## 9. Implementation progress

- Task 2.1: strict visual scene JSON Schema and schema tests implemented.
- Task 2.2: fail-closed runtime validation, approved-script hash binding and order checks implemented.
- Task 2.3: secure one-shot Wekoya client implemented for the two allow-listed candidates (DeepSeek and Inkling). It uses `WEKOYA_API_KEY` through environment injection, never retries, limits response size, and emits only safe diagnostics. Offline tests run without credentials or network access.
- Task 2.4: manual live comparison is not yet run. It requires a separately approved dispatch because it makes two external API requests. No candidate is selected until those measured results exist.


## 10. Scene Generation V2

The original full-scene model output was too verbose and frequently truncated or failed schema validation. V2 changes the boundary: the AI returns compact, enum-only creative decisions for each approved scene. It still chooses the visual composition, background, camera, movement, actor pose/expression and visual props. Python supplies exact positions, scales, facing and connector endpoints.

The V2 generator sends each approved scene's text and visual hint rather than duplicating the full narration, and it does not ask the model to reproduce the production schema or source hash. Python attaches the SHA-256 of the exact approved script file, expands the decisions, and runs the unchanged production validator before writing the scene plan.

Safety limits: one request, no retries, 1,200 maximum completion tokens, 60-second socket-operation timeout, 64 KiB response cap, 16 KiB compact prompt cap, 500-character per-scene narration limit and 350-character visual-hint limit. Safe diagnostics record whether a failure occurs before response headers, while reading the body, or while parsing the response. A timeout before headers does not identify whether the Wekoya Bridge or upstream model is responsible. Offline tests mock the HTTP response and never call the AI provider. A live model test remains separately gated by explicit owner approval.

Implementation branch: `scene-generation-v2`. The branch is isolated from `stickman-engine`; no merge or production routing change is performed by this task.


Latest offline verification: **105 tests passed**, including the real FFmpeg MP4 render → quality-gate integration test; `python -m compileall -q scripts/stickman` passed. See [GitHub Actions run #46724611366](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/46724611366). The model API was not called; live testing remains separately gated.


## 11. Stage 3 — graphics and rendering

Implemented on `scene-generation-v2`:

- Pillow renders 2D stickman characters, props, connectors, preset backgrounds and caption panels at 2× supersampling before resizing to the fixed vertical frame.
- Scene text comes only from the approved script. The renderer does not let the model supply captions or modify narration.
- Piper word timings determine scene intervals. Inter-scene pauses are preserved, the opening scene begins at video time zero, and the final scene ends with the audio.
- FFmpeg applies allow-listed camera movement and motion treatments, joins scene segments, and muxes the existing narration.
- The output profile is fixed to 1080×1920 at 30 fps, H.264 video and AAC audio.

## 12. Stage 4 — QA and integration

Implemented on `scene-generation-v2`:

- `pipeline.py` validates the script-bound scene plan, renders the MP4 and runs the quality gate in sequence.
- `qc.py` checks duration, dimensions, frame rate, H.264/AAC streams and black-frame segments. Missing media/tools or failed checks produce a fail verdict.
- The integration test generates temporary approved script/scene/audio fixtures, renders a real MP4 with FFmpeg, then verifies it through the quality gate.
- The dedicated offline workflow runs the full suite and Python compile check. The Make video push-validation job also runs the repository tests; its actual video job is skipped for push events.
- Offline checks do not call the AI provider, deliver to Telegram, or publish to YouTube. The production workflow calls Wekoya only when the owner explicitly continues from script generation into video production.

A passing technical report is not a substitute for owner review of the rendered video.
