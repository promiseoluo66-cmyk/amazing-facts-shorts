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

Install the runtime validator dependency with `python3 -m pip install -r requirements-stickman.txt`. Run validation with `python3 -m scripts.stickman.validate --scene-plan output/stickman/scenes.json --script output/script.json`. Validation fails closed for malformed/oversized JSON, duplicate keys, invalid schema fields, mismatched script hashes, changed narration, missing/duplicate/reordered scenes, or scene-count mismatch. The validator reads but never modifies the approved script.\n\nThe renderer must consume the existing script, Piper narration and word timings. It writes the shared video and quality handoff files only inside its own selected workflow. Never accept executable instructions from generated JSON.
