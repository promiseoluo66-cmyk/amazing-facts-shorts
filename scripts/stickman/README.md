# Stickman Engine source package

This folder contains Engine 2 only. It must not import or execute `scripts/render.py`, which is the existing stock-footage renderer.

## Scene contract (Task 2.1)

- `scene.schema.json` is the authoritative JSON Schema Draft 2020-12 contract, version 1.
- `schema.py` loads the schema using only the Python standard library.
- Each scene points to one existing approved-script scene through `script_scene_index`. Scene order and the approved script's wording remain authoritative.
- The plan contains only bounded visual choices: preset backgrounds/layouts, stickman poses and expressions, known prop types, connectors and preset camera/motion choices.
- Captions are not accepted from model output. Any on-screen narration or caption text must be drawn from the approved `output/script.json`; audio timing must come from Piper's `output/voice/words.json`.
- Unknown fields, free-form text, arbitrary URLs, SVG/HTML/code, external asset paths, and unlisted visual instructions are rejected by the schema.
- The schema caps the scene count and per-scene visual elements so generated output cannot request unbounded rendering work.

## Planned modules

- `validate.py`: fail-closed runtime validation, exact approved-script SHA-256 binding, and ordered one-to-one scene mapping.
- `scene_generate.py`: visual-only scene generation from an already approved script.
- `characters.py`: deterministic 2D stickman drawing primitives and poses.
- `props.py`: reusable safe educational objects and diagram elements.
- `templates.py`: reusable scene layouts and transitions.
- `render.py`: image/frame generation and FFmpeg assembly.
- `qc.py`: fail-closed media and visual-output checks.
- `model_test.py`: manual, non-production comparison of the three configured GonkaRouter models.

Install the runtime validator dependency with `python3 -m pip install -r requirements-stickman.txt`. Run validation with `python3 -m scripts.stickman.validate --scene-plan output/stickman/scenes.json --script output/script.json`. Validation fails closed for malformed/oversized JSON, duplicate keys, invalid schema fields, mismatched script hashes, changed narration, missing/duplicate/reordered scenes, or scene-count mismatch. The validator reads but never modifies the approved script.

The renderer must consume the existing script, Piper narration and word timings. It writes the shared video and quality handoff files only inside its own selected workflow. Never accept executable instructions from generated JSON.

## GonkaRouter model client (Task 2.3)

- `model_test.py` is a diagnostic-only OpenAI-compatible client for the existing GonkaRouter proxy.
- The allow-list contains the documented DeepSeek, GLM and MiniMax candidate IDs. An ID is not considered available until the separate live comparison confirms it.
- Each model call makes exactly one POST request. There are no retries or fallback models.
- The client reads `GONKA_API_KEY` from the environment, applies a 60-second timeout and a 128 KiB response limit, and reports only HTTP status, latency, JSON validity and safe token-usage counters.
- Raw provider response bodies, generated content, credential values and provider error details are never written to files or printed.
- The client does not generate scenes, modify the approved script, create a video, contact Telegram or publish anything.
- Offline tests run with `python -m pytest -q tests/test_stickman_model_test.py`. The isolated GitHub Actions workflow does not receive the Gonka secret and does not make live provider calls.

A live comparison is isolated in `.github/workflows/stickman-model-comparison.yml` and is triggered only with `workflow_dispatch`. It passes `GONKA_API_KEY` only to the diagnostic step, makes one request per allow-listed model with no retries, prints a sanitized JSON report, and has read-only repository permissions. It does not create artifacts or invoke production video, Telegram, or publishing workflows. Start it from the Actions tab while viewing the `stickman-engine` branch, selecting **Stickman live model comparison** and **Run workflow**.
