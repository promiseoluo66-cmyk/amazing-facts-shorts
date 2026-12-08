# Stage 3 completion and final acceptance audit

**Status:** Complete  
**Date:** 8 December 2026  
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Branch:** `docs/stickman-completion-roadmap`  
**Verified implementation head:** `f216b17576aaded99bd63a8e8bef9fc5d2df2bd0`

## Scope

Stage 3 is the visual scene-planning stage (tasks 3.1–3.7). It is not a model-performance benchmark and it does not authorize Stage 4, live provider requests, production video generation, delivery, uploads or publishing.

## Acceptance checklist

- [x] Tasks 3.1–3.7 are implemented and individually recorded in `stickman_pipeline/task_ledger.json`.
- [x] The model returns compact allow-listed visual decisions; Python retains authority over geometry, rig transforms, rendering and exact scene expansion.
- [x] Scene plans are schema-validated and bound to the exact approved script bytes with SHA-256.
- [x] Every direct Wekoya API request entry point uses the shared fail-closed gate `WEKOYA_LIVE_API_APPROVED=YES` immediately before the request:
  - `scripts/pick_topic.py` — topic refill request
  - `scripts/generate_script.py` — script-generation request
  - `scripts/factcheck.py` — fact-check request, including direct script execution
  - `scripts/stickman/model_test.py` — model probe/comparison
  - `scripts/stickman/scene_benchmark.py` — scene benchmark
  - `scripts/stickman/scene_generate.py` — production scene generation
- [x] All eight Wekoya workflow entry points use default-false owner confirmation: `daily.yml`, `script-generator.yml`, `make-video.yml`, `wekoya-minimal-probe.yml`, `wekoya-diagnostic.yml`, `stickman-model-comparison.yml`, `stickman-scene-benchmark.yml` and `stickman-wekoya-v2-comparison.yml`.
- [x] Scheduled and push-triggered runs cannot set the manual confirmation input; the workflow environment only enables the shared gate for an owner-triggered manual dispatch with the confirmation set.
- [x] Offline regression coverage proves unapproved fact-check, topic-refill and script-generation paths stop before network access, and checks workflow confirmation controls.
- [x] The task ledger and tests now require Stage 3 completion evidence.

## Final CI evidence

| Workflow | Run | Result |
|---|---:|---|
| Stickman unit tests | [#142](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48180484326) | 216 pytest tests passed in 5.47s; Stickman compileall passed |
| Make video validation | [#536](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48180484364) | 216 offline unittest tests passed in 5.755s; compileall and real FFmpeg MP4 render/QC integration passed; video-generation jobs skipped |

The earlier 212-test runs remain historical evidence; Runs #142 and #536 supersede them for the final acceptance audit.

## Safety boundaries observed

No live Wekoya request, production video generation, Telegram delivery, schedule change, upload, publishing, merge or deployment was performed. CI used offline/mocked provider tests only. The separate production approval and private-upload controls remain intact.

## Review and decision

The full changed surface was checked by an author self-review because no independent reviewer/subagent tool was available. The repository owner explicitly authorized the Stage 3 exit audit and conditional completion in chat. All Stage 3 acceptance checks above passed, so Stage 3 is marked **complete**. Stage 4 remains **not started** and requires separate approval.
