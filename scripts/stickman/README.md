# Stickman Engine source package

This folder contains Engine 2 only. It must not import or execute `scripts/render.py`, which is the existing stock-footage renderer.

## Scene contract (Task 2.1)

- `scene.schema.json` is the authoritative JSON Schema Draft 2020-12 contract, version 1.
- `schema.py` loads the schema using only the Python standard library.
- Each scene points to one existing approved-script scene through `script_scene_index`. Scene order and the approved script's wording remain authoritative.
- The plan contains only bounded visual choices: preset backgrounds/layouts, stickman poses and expressions, known prop types, connectors and preset camera/motion choices.
- Captions are not accepted from model output. Any on-screen narration or caption text must be drawn from the approved `output/script.json`; audio timing must come from Piper's `output/voice/words.json`.
- Unknown fields, free-form text, arbitrary URLs, SVG/HTML/code, external asset paths, and unlisted visual instructions are rejected by the schema.
- The schema caps scene count and per-scene visual elements to bound rendering work.

Install with `python3 -m pip install -r requirements-stickman.txt`. Validate with `python3 -m scripts.stickman.validate --scene-plan output/stickman/scenes.json --script output/script.json`. The validator reads but never modifies the approved script.

## Model evaluation

- `model_test.py` performs a short API/JSON-format smoke test.
- `scene_benchmark.py` performs a controlled, realistic scene-planning comparison using one fixed seven-scene sample, the production JSON Schema and the production approved-script binding validator.
- Both diagnostics use the existing GonkaRouter proxy and `GONKA_API_KEY` environment secret. Each makes exactly one request per allow-listed model, sequentially, with no retries.
- The benchmark reports schema validity, approved-script binding, latency, token usage and objective visual-structure metrics. It never prints generated scene JSON or credentials, and never creates a video or contacts Telegram/YouTube.
- The benchmark is manual-only: run `python -m scripts.stickman.scene_benchmark` from the stickman-engine branch's dedicated GitHub Actions workflow. A passing result indicates technical schema compliance, not factual verification or final artistic quality.

## Remaining planned modules

- `scene_generate.py`: production visual-only scene generation after model selection.
- `characters.py`, `props.py`, `templates.py`: deterministic graphics primitives.
- `render.py`: Pillow frame generation and FFmpeg assembly.
- `qc.py`: fail-closed media and visual-output checks.

Never accept executable instructions from generated JSON. Stock-footage Engine 1 remains the production default; no production routing or publishing is enabled by this benchmark.


### MiniMax batching diagnostic

- `minimax_diagnostic.py` confirmed that a single seven-scene response was cut off at the provider's 5,000-token output ceiling (`finish_reason=length`).
- `minimax_batched_diagnostic.py` tests a safer alternative: sequential batches of at most two scenes, each with a 900-token output allowance (up to 3,600 output tokens across four requests). Each batch is checked against the production scene schema and expected scene indices before proceeding.
- The complete combined plan must still pass the existing production validator and approved-script hash binding.
- It stops at the first failed batch, does not retry, and never logs raw generated content or credentials. It is a manual diagnostic only; it does not write production files or create/publish a video.
- Each diagnostic run can make up to four live MiniMax requests. Run it only after explicit approval because it consumes API quota.


## Scene Generation V2 (offline-tested implementation)

- `scene_generate.py` asks the model for compact creative choices only: background, layout, camera, motion, actor pose/expression, and up to three approved props plus two connector types per scene.
- The prompt includes only the approved scene sentence and its visual hint; it does not resend the complete narration or full production schema.
- Python deterministically supplies positions, scales, facing direction and connector endpoints, then expands the result to the unchanged version-1 scene format.
- The production validator remains mandatory. Invalid or incomplete output is rejected; the script is never modified.
- One allow-listed model request maximum, 1,200 completion-token allowance, 60-second timeout, 64 KiB response cap, 16 KiB prompt cap, per-scene text/hint limits, and no retries.
- Configure the selected allow-listed model with `STICKMAN_MODEL`; use the existing `GONKA_API_KEY` secret. The CLI writes `output/stickman/scenes.json` only after the entire plan passes validation.
- All unit tests use mocked responses. Implementation and offline testing do not contact GonkaRouter or consume model credits. A live model run remains a separate, explicitly approved test.

- Latest offline verification on the `scene-generation-v2` branch: **92 tests passed**; Stickman compile check passed. This did not contact GonkaRouter.
