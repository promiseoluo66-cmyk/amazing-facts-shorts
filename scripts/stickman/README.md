# Stickman Engine source package

This folder contains Engine 2 only. It must not import or execute `scripts/render.py`, which is the existing stock-footage renderer.

## Scene contract and validation

- `scene.schema.json` is the authoritative JSON Schema Draft 2020-12 contract, version 1.
- `schema.py` loads the schema.
- Each scene points to one existing approved-script scene through `script_scene_index`. Scene order and approved wording remain authoritative.
- The plan contains only bounded visual choices: preset backgrounds/layouts, stickman poses and expressions, known prop types, connectors and preset camera/motion choices.
- Captions are not accepted from model output. On-screen scene text is copied from `output/script.json`; audio timing comes from Piper's `output/voice/words.json`.
- Unknown fields, free-form instructions, arbitrary URLs, SVG/HTML/code and unlisted visual instructions are rejected.
- The validator binds the plan to the exact approved script using SHA-256 and fails closed.

Install with `python3 -m pip install -r requirements-stickman.txt`. Validate with:

```bash
python3 -m scripts.stickman.validate --scene-plan output/stickman/scenes.json --script output/script.json
```

The validator reads but never modifies the approved script.

## Scene Generation V2

- `scene_generate.py` asks the model for compact creative choices only: background, layout, camera, motion, actor pose/expression, and approved props/connectors.
- The prompt includes each approved scene sentence and visual hint, not a duplicate of the full narration or production schema.
- Python deterministically supplies positions, scales, facing direction and connector endpoints, then expands choices into the unchanged version-1 scene format.
- The production validator remains mandatory. Invalid or incomplete output is rejected; the script is never modified.
- One request maximum, 1,200 completion-token allowance, 60-second socket-operation timeout, 64 KiB response cap, 16 KiB prompt cap, per-scene text/hint limits and no retries.
- Diagnostics distinguish failure before response headers, while reading the response body, and while parsing the response. A timeout before headers cannot identify whether the proxy or upstream model is responsible.
- The active allowlist contains the approved Wekoya models. Use the `WEKOYA_API_KEY` secret and `STICKMAN_MODEL` setting. A live model run remains separately gated by explicit approval.
- Offline tests use mocked responses and do not contact Wekoya or consume model credits.

## Graphics, sprite rig and rendering — Stages 3–4.8

- `render.py` uses Pillow drawing primitives with 2× supersampling for backgrounds, props, connectors and script-derived caption panels. Characters are assembled by `sprite_rig.py` from the 14 approved Stage 4.7 RGBA body-part PNGs.
- The loader verifies the exact manifest asset set, filenames, dimensions, RGBA format and SHA-256 hashes. A missing or altered sprite fails closed before the final MP4 can be replaced.
- The approved sprite artwork already contains the cap, hoodie sleeves/body, gloves and sneakers. The torso's sleeves are used as the upper-arm artwork; separate upper-arm PNGs remain manifest-verified but are not drawn a second time. Forearms and gloves attach at measured sleeve/wrist pivots; legs and shoes attach at knee/ankle pivots.
- Walk/run cycles swing the legs and forearms; wave raises the forearm from its torso sleeve cuff. Motion is deterministic from frame index and rendered at the existing 30-fps output rate. Scenes with animated actions use frame sequences; static scenes retain the still-image path.
- The deterministic layout expansion in `scene_generate.py` supplies bounded actor/prop coordinates. Scene schema version 1, approved script wording and Piper timing remain unchanged.
- FFmpeg assembles each timed scene, applies approved camera presets (static, zoom, pan) and motion treatments, joins scenes, and attaches the existing Piper narration.
- Scene boundaries are aligned to Piper word timings. Pauses are preserved; the first scene starts at video time zero and the last scene ends with the narration.
- The output profile is fixed at 1080×1920, 30 fps, H.264 MP4 with AAC audio, within the existing 15–59.5 second Shorts duration window.
- The renderer validates the approved script and scene plan before rendering. It writes to a temporary file and only replaces the final MP4 after successful encoding.
- This is the Stage 4.8 pivot-based sprite assembly and basic action preview, not the full hierarchical skeletal/IK and keyframe system reserved for Stages 5–6.

## Quality and integration — Stage 4

- `qc.py` validates the script-bound scene plan and inspects the final MP4 using FFprobe/FFmpeg.
- A pass requires the correct dimensions, frame rate, codecs, duration, audio stream and no detected black segments. Missing tools, missing media, invalid metadata or failed black-frame checks fail closed.
- `pipeline.py` orchestrates validation → render → quality gate. Any render/validation error writes a fail report; it never marks a failed video as passing.
- Run the pipeline after a valid scene plan and Piper audio already exist:

```bash
python3 -m scripts.stickman.pipeline \
  --script output/script.json \
  --scene-plan output/stickman/scenes.json \
  --words output/voice/words.json \
  --audio output/voice/narration.mp3 \
  --video output/video/final.mp4 \
  --quality output/quality.json
```

The pipeline does not call an AI model, Telegram or YouTube. A passing technical report does not replace owner review of the actual video.

## Model evaluation

- `model_test.py` performs a short API/JSON-format smoke test.
- `scene_benchmark.py` performs a controlled seven-scene comparison using the production schema and approved-script binding validator.
- Diagnostics use the Wekoya Bridge and `WEKOYA_API_KEY`, make one request per allow-listed model with no retries, and report safe diagnostics only.
- Model diagnostics are manual-only and are separate from rendering. Do not dispatch them without explicit approval.

## Isolation and production safety

- These Stage 4.8 changes are confined to `docs/stickman-completion-roadmap`; `main` is unchanged and no merge or deployment was performed.
- The offline unit-test workflow installs FFmpeg and Pillow, runs the full suite and retains a temporary Stage 4.8 render-proof artifact. The Make video push-validation job runs offline tests only; its actual video job is skipped for push events.
- Stage 4.8 did not call Wekoya or Pollinations, access a private API key, spend credits, send Telegram messages or publish/upload to YouTube.
- The separate approval workflow and all production safeguards remain unchanged. Never accept executable instructions from generated JSON, change the approved script, or send generated content to publishing automatically.
