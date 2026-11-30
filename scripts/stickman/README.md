# Stickman Engine source package

This folder contains Engine 2 only. It must not import or execute `scripts/render.py`, which is the existing stock-footage renderer.

Planned modules:
- `schema.py`: versioned visual-scene data contract.
- `validate.py`: strict schema, value, timing and resource limits.
- `scene_generate.py`: visual-only scene generation from an already approved script.
- `characters.py`: deterministic 2D stickman drawing primitives and poses.
- `props.py`: reusable safe educational objects and diagram elements.
- `templates.py`: reusable scene layouts and transitions.
- `render.py`: image/frame generation and FFmpeg assembly.
- `qc.py`: fail-closed media and visual-output checks.
- `model_test.py`: manual, non-production comparison of the three configured GonkaRouter models.

The renderer must consume the existing script, Piper narration and word timings. It writes the shared video and quality handoff files only inside its own selected workflow. Never accept executable instructions from generated JSON.
