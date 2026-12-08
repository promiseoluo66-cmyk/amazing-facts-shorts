# Stage 1.5 — Architecture and workflow reconciliation

**Status:** IMPLEMENTED — final offline CI run #449 is queued. Initial run #447 exposed one new test assertion wording mismatch (all other tests passed); the assertion was corrected in commit ce3f58f. Do not mark fully verified until #449 passes.
**Branch:** docs/stickman-completion-roadmap
**Production baseline:** main, inspected read-only.
**Scope:** Consolidate the architecture, folder ownership, real workflow behavior, dependency order and test gates. No production schedule/provider/upload behavior is changed.

## 1. Single source of truth for ownership

The earlier documents contained two competing-looking layouts. The settled architecture is:

- Root `stickman_pipeline/`: channel-level coordination only — schedule/niche configuration, job identity/state, idempotency, thin adapters and one future coordinator.
- Existing root scripts: retain ownership of topic discovery/research, script generation/fact-checking, Piper voice, approval preparation and YouTube delivery.
- Existing `scripts/stickman/`: sole video engine — scene contract/planning/validation, future character rig and animation modules, environment/props, existing Pillow/FFmpeg renderer, QC and `pipeline.py`.
- `assets/stickman/`: reusable original art, character sprites, clothing, props and rig source assets.
- `output/stickman/jobs/<job_id>/`: generated per-job inputs, manifests, frames, audio, MP4 and quality report.
- `.github/workflows/`: triggers and CI only. Workflows must call repository scripts rather than reimplement orchestration.

The root package must not contain a second research engine, script generator, voice engine, renderer, media QC system or uploader. Its `engine_v2.py` remains a thin adapter to `scripts.stickman.pipeline.run_pipeline`.

## 2. Verified workflow reality on main

| Workflow | Current executable behavior | Architecture implication |
|---|---|---|
| `.github/workflows/daily.yml` | Cron at 08:00, 14:00 and 19:00 UTC. Header documents 09:00, 15:00 and 20:00 WAT. It picks/researches topics and starts script generation. | These are three topic/script runs, not three completed videos. This differs from the proposed 08:00, 12:00 and 18:00 local slots. Do not change cron until the intended timezone and slot times are explicitly confirmed. |
| `.github/workflows/script-generator.yml` | Manual dispatch; researches via Tavily when facts are absent, generates through Wekoya/DeepSeek and defaults `continue_to_video=false`. | Existing research/script route is reused. Video continuation is not automatic by default. |
| `.github/workflows/make-video.yml` | Manual video dispatch; workflow-run listener; push/PR offline validation. The production video job verifies the exact upstream run, pause state, Telegram configuration, fact-checks, Piper, scene plan, Engine V2 and quality checks. | Keep production generation gated. Push/PR validation must not trigger the live video job. |
| `.github/workflows/approve-video.yml` | Validates the exact job/run and owner decision; uploads only after approval and sets YouTube privacy to private. | Preserve the owner approval and private-upload boundary. No public auto-upload. |
| `.github/workflows/graphify.yml` | Separate code-only graph build on main push/PR paths and weekly schedule. | Preserve exactly; do not add a second graph workflow or alter Graphify in this stage. |

## 3. Schedule and niche reconciliation

Proposed editorial slots remain 08:00, 12:00 and 18:00 in the owner's intended local timezone:
1. Dumb Criminals & Bizarre History — comedic.
2. Dark Psychology & Human Behavior — educational/relatable.
3. Blended crime/history and psychology.

The currently observed main workflow runs at 09:00, 15:00 and 20:00 WAT. The desired timezone is not confirmed in the implementation plan. No cron changes are included in Stage 1.5. The next schedule implementation must require an explicit timezone and prove correct UTC conversion.

## 4. Dependency-ordered implementation plan

Machine-readable plan: `stickman_pipeline/implementation_plan.json`.

| Phase | Work | Depends on | Primary owner |
|---|---|---|---|
| 2 | Research, niche selection and script contract | — | Existing root research/script/fact-check scripts plus package config/jobs |
| 3 | Visual asset pipeline | 2 | `scripts/stickman/assets/` |
| 4 | Character rig compatibility and integration | 3 | `scripts/stickman/character/` |
| 5 | Continuous animation and scene interaction | 4 | `scripts/stickman/animation/`, `environment/` |
| 6 | Audio/subtitle synchronization | 2 and 5 | Existing `scripts/voice.py`, optional timing bridge |
| 7 | Video assembly and quality assurance | 3, 5 and 6 | Existing render/pipeline/QC, extended only as needed |
| 8 | Three complete daily end-to-end jobs | 7 | Root package coordinator and thin workflow trigger |
| 9 | Owner review and delivery | 8 | Existing approval and private upload workflow |

Each phase defines deliverables and acceptance criteria in the JSON plan. No later phase may bypass a failed prerequisite. Only create a new subfolder when its first tested implementation is ready.

## 5. Runtime and dependency decisions

- Keep Pillow, FFmpeg and the current renderer as the working baseline.
- PySpine V2 remains an isolated rig compatibility experiment, not yet a production dependency.
- Do not add Pygame unless the selected runtime requires it; CI must support headless export.
- Keep Piper as the current voice implementation; Edge-TTS must pass interface/timing regression tests before adoption.
- Keep Wekoya as the current DeepSeek-compatible bridge; direct DeepSeek API changes require a separate credential/free-limit review.
- Pollinations remains gated until endpoint, authentication, free-tier limits, terms and `nologo` support are verified.
- Do not add MoviePy when existing FFmpeg covers the requirement.
- Pin only dependencies proven necessary by isolated tests. Do not copy external repositories' dependency files wholesale.

## 6. Tests added for this architecture

- `stickman_pipeline/implementation_plan.json`: dependency graph, ownership, slot timezone status, and acceptance gates.
- `tests/test_stickman_implementation_plan.py`: validates unique phase IDs, resolvable dependencies, acyclic graph, separated package/engine ownership, unresolved timezone and approval gates.
- Existing adapter regression tests remain in `tests/test_stickman_pipeline_adapter.py`.
- Make-video validation now compiles `stickman_pipeline` as well as `scripts` and `tests`, then runs the complete offline unittest suite.
- No test calls Wekoya, Tavily, Pollinations, TTS, Telegram or YouTube.

## 7. Boundaries retained

No main-branch workflow, schedule, provider, voice, renderer, Graphify, upload or publication behavior was changed. All Stage 1.5 implementation is confined to `docs/stickman-completion-roadmap`. No paid/live API call or video render was started.

## 8. Completion checklist

- [x] Root package and Engine V2 ownership reconciled.
- [x] Actual main workflow behavior documented against the proposal.
- [x] Schedule mismatch and timezone gate recorded; cron left unchanged.
- [x] Dependency-ordered plan committed in JSON.
- [x] Automated tests added for dependency graph and safety boundaries.
- [x] CI compile command expanded to include `stickman_pipeline`.
- [x] Graphify workflow preserved without edits or duplication.
- [ ] GitHub Actions offline validation passes. Run #447: one new assertion failed; fixed in ce3f58f. Run #449 is queued for the corrected commit.

**Stage 1.5 is implementation-complete; mark fully verified only after the Actions run passes.**
