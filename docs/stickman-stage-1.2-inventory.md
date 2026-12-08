# Stage 1.2 — Existing Stickman Engine inventory

Repository: promiseoluo66-cmyk/amazing-facts-shorts  
Audited ref: main  
Base commit: 94ceb76d9d0eeed6d199034b7c5f0436fb6191a  
Inventory date: 8 December 2026

This records files and contracts present on the audited main ref. It does not claim every proposed feature is implemented.

## 1. Existing Engine V2 source

| Path | Responsibility | Decision |
|---|---|---|
| scripts/stickman/README.md | Usage, contracts and safety notes | Keep; reconcile stale production-default wording later |
| scripts/stickman/schema.py | Loads/checks schema version | Reuse unchanged |
| scripts/stickman/scene.schema.json | Draft 2020-12 visual scene contract, v1 | Reuse; extend only with tested changes |
| scripts/stickman/validate.py | Fail-closed validation and approved-script SHA-256 binding | Reuse unchanged |
| scripts/stickman/scene_generate.py | Compact enum-based Wekoya scene decisions and deterministic expansion | Reuse; live calls gated |
| scripts/stickman/render.py | Pillow scenes/character/props and FFmpeg output | Reuse; current renderer is not a skeletal sprite rig |
| scripts/stickman/qc.py | Fail-closed MP4 inspection | Reuse unchanged |
| scripts/stickman/pipeline.py | Validation → render → quality gate | Sole authoritative Engine V2 render orchestrator |
| scripts/stickman/model_test.py | Manual model smoke test | Keep manual-only |
| scripts/stickman/scene_benchmark.py | Manual scene-generation benchmark | Keep manual-only |

Root scripts/render.py is a separate legacy stock-footage executable and must not be imported as Engine V2 renderer.

## 2. Regression tests

| Test file | Coverage observed |
|---|---|
| tests/test_stickman_schema.py | Schema version, unknown-field rejection, bounds, valid/invalid plans |
| tests/test_stickman_validate.py | Script hash binding, ordering/count, narration equality, malformed/unsafe JSON |
| tests/test_stickman_scene_generate.py | Scene generator behavior |
| tests/test_stickman_render.py | Audio-word timeline, pause preservation, render profile, camera/motion, poses/expressions/props, real FFmpeg MP4 integration |
| tests/test_stickman_qc.py | Metadata, dimensions, audio, black frames and fail-closed behavior |
| tests/test_stickman_pipeline.py | Validation/render/QC order and failure behavior |
| tests/test_stickman_model_test.py | Model smoke-test behavior |
| tests/test_stickman_scene_benchmark.py | Benchmark behavior |

Five core test files inspected contain 4 pipeline tests, 7 schema tests, 10 validation tests, 20 renderer tests and 5 QC tests. This is an inventory, not a fresh test execution.

## 3. Workflow map

| Workflow | Current observed responsibility | Boundary |
|---|---|---|
| .github/workflows/daily.yml | Three daily topic/research runs at 08:00, 14:00, 19:00 UTC (09:00, 15:00, 20:00 WAT) | Does not produce three complete videos |
| .github/workflows/script-generator.yml | Tavily research and Wekoya script generation | Video continuation defaults false |
| .github/workflows/make-video.yml | Manual video job plus offline push/PR validation; fact-check, Piper, scene generation, Engine V2 render, approval record | Live video job is workflow-dispatch only |
| .github/workflows/approve-video.yml | Owner decision and private YouTube upload | Preserve approval gate/private visibility |
| .github/workflows/stickman-unit-tests.yml | Offline Stickman regression workflow | Preserve |
| .github/workflows/graphify.yml | Graphify code-only map | Already integrated; do not edit/duplicate |
| Model/scene diagnostic workflows | Manual model comparison and benchmark | Keep separate from production |

The audited Make video workflow calls python3 -m scripts.stickman.scene_generate followed by python3 -m scripts.stickman.pipeline.

## 4. Upstream inputs and output contracts

| Stage | Existing input | Existing output / contract |
|---|---|---|
| Topic selection | data/topics.json; Wekoya/Tavily credentials from Actions secrets | Selected topic and pick context/status |
| Research | Topic and Tavily retrieval | output/facts.txt with source URLs; workflow requires at least 300 chars and two URLs |
| Script generation | Topic + source facts + Wekoya | output/script.json with narration and 7–9 scenes |
| Fact-check | Script + source facts | output/factcheck.json; gate requires each narration sentence supported or no_claim and scene text exactly equal narration |
| Voice | output/script.json + Piper | output/voice/narration.mp3 and output/voice/words.json |
| Visual planning | Approved script + visual hints | output/stickman/scenes.json, schema v1 and SHA-256 bound to exact script |
| Render/QC | Script, scene plan, Piper words/audio | output/video/final.mp4 and output/quality.json; verdict pass only after successful checks |
| Approval handoff | MP4, script and passing quality report | data/youtube/approvals/<job_id>.json and retained artifact |
| Upload | Explicit owner approval, exact artifact and Google credentials | YouTube visibility forced to private; duplicate hashes checked |

Engine V2 defaults: script output/script.json; scene plan output/stickman/scenes.json; word timings output/voice/words.json; audio output/voice/narration.mp3; video output/video/final.mp4; quality output/quality.json. Approval additionally requires the script and passing quality report.

## 5. Findings and constraints

1. Current renderer is procedural 2D Pillow line-art. Separate sprite parts, clothing attachments and hierarchical skeletal rig are not evidenced in this source inventory.
2. Voice generation is Piper and produces approximate word timings. Edge-TTS/SRT is not in the audited implementation.
3. Script/fact-check/scene provider calls use Wekoya; direct DeepSeek endpoint integration is not established by these files.
4. Pollinations asset generation is not present in the audited Engine V2 file set.
5. Daily scheduling creates topic/script jobs at three UTC times; it does not establish three completed videos per day.
6. Approval workflow sets YouTube visibility to private and requires owner decision. Public auto-upload is not enabled.
7. Existing Engine V2 renderer and tests remain the authoritative rendering/QC path until replacement is proven and approved.
8. Graphify workflow is present and must remain untouched.
9. scripts/stickman/README.md says Engine 1 remains production default, while audited make-video.yml routes video generation through Engine V2. Reconcile this documentation inconsistency in a later task; do not infer production state from README alone.

## 6. Dedicated folder boundary

The requested top-level stickman_pipeline/ package is the channel-level orchestration boundary. It does not replace or duplicate scripts/stickman/pipeline.py.
- stickman_pipeline/: future niche/slot selection, job manifests, stage coordination and adapters.
- scripts/stickman/: existing scene schema, validation, scene generation, rendering and media QC.
- Existing root scripts: topic/research/script/fact-check/Piper/approval/upload remain in place until a tested migration task explicitly changes them.
- Workflows call a high-level entry point only after it exists and has offline tests.

The package README defines the staged layout. Subdirectories are created only with their first tested module, not as empty placeholders.

## 7. Stage 1.2 completion

- [x] Existing Engine V2 source files mapped.
- [x] Existing Stickman regression tests mapped.
- [x] Relevant workflows mapped.
- [x] Existing inputs, outputs and approval contracts mapped.
- [x] stickman_pipeline/ ownership boundary and orderly target layout documented.
- [x] No existing source, workflow, Graphify integration or output contract overwritten.

Not included: full branch/PR reconciliation, workflow/documentation reconciliation, live provider verification, rig compatibility experiment, or implementation of future orchestration modules. Those belong to later roadmap tasks.
