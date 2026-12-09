# Stickman Master Architecture — Dual-Niche Proposal

**Status:** Architecture proposal and Stage 1.2–1.6 planning/integration artifacts are recorded on docs/stickman-completion-roadmap. Production workflows, live provider calls and publishing remain unchanged and gated.

**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`

## 1. Channel strategy and daily schedule

The channel will use one consistent animated-stickman visual identity, voice and pacing across two core niches and one blended daily slot.

| Slot | Content |
|---|---|
| 8:00 AM | Niche A — Dumb Criminals & Bizarre History (comedic storytelling) |
| 12:00 PM | Niche B — Dark Psychology & Human Behavior (educational/relatable) |
| 6:00 PM | Blended topic combining crime/history with psychology/behavior |

The stickman design remains consistent. Hats, clothing details and props may change to fit each story (for example, a ski mask or cowboy hat).

**Timezone must be fixed before workflow implementation.** GitHub Actions cron uses UTC. For Nigeria local time (WAT, UTC+1), the requested 08:00, 12:00 and 18:00 slots correspond to UTC cron hours 07:00, 11:00 and 17:00. A cron expression of `0 8,12,18 * * *` instead runs at 09:00, 13:00 and 19:00 in Nigeria. The workflow must explicitly use the owner's intended timezone.

## 2. Phase 1 — Research and scripting

### Tavily research
- Use the `tavily-python` package and Tavily API.
- Research a real, verifiable bizarre story appropriate to the scheduled slot.
- Save source-backed raw research to the job's `current_story.txt`.
- Preserve source URLs and evidence; do not treat an unsupported search snippet as a verified fact.

### DeepSeek scripting
- Use the `openai` Python package with the DeepSeek-compatible endpoint `https://api.deepseek.com`.
- Read the research file and produce a fast-paced script targeting approximately 45 seconds.
- Output validated JSON containing at minimum: `niche_category`, `scenes`, `dialogue`, `stickman_actions`, `stickman_props`, viral title, description and hashtags.
- Validate claims and script structure before downstream generation. A script must not invent factual details beyond its evidence.

## 3. Phase 2 — Pollinations image assets

- Use Python `requests` and the account's Pollinations Seed-tier API credentials.
- Load the credential only from `os.getenv("POLLINATIONS_API_KEY")` / GitHub Secrets.
- Include the requested `nologo=true` parameter.
- Respect the requested five-second delay between image requests.
- Generate backgrounds and complex factual images; draw the recurring stickman programmatically for character consistency.
- Verify the actual endpoint, authentication, Seed-tier allowance, parameter support, usage terms and free limits before enabling live calls. Do not assume the tier is unlimited or that a no-logo parameter is supported until verified.
- Use timeouts, bounded retries, safe diagnostics and caching. Offline tests must mock provider calls.

## 4. Phase 3 — Audio

- Evaluate and integrate `edge-tts` for voice generation.
- Generate MP3 narration and matching SRT subtitles from the approved script dialogue.
- Verify subtitle timing against the actual generated audio; do not assume dialogue text alone provides accurate timings.
- Preserve the existing Piper voice interface and working output until Edge-TTS passes quality, timing and regression tests. Avoid creating duplicate audio pipelines.

## 5. Phase 4 — Continuous skeletal animation

This is a hard requirement: no static slideshow output.

- Evaluate PySpine, especially the newer PySpine V2 implementation, before building a custom rig.
- If PySpine is unsuitable, implement a custom skeletal rig using the selected Python graphics runtime.
- Draw the stickman consistently in code and attach clothing and props to named bone pivots.
- Parse validated `stickman_actions` and animate appropriate bones for actions such as walking, waving, pointing, holding and interacting with props.
- Render continuous movement at exactly 30 FPS.
- Apply a Ken Burns pan/zoom treatment to factual still images where appropriate.
- Verify movement through rendered frame sequences and actual MP4 playback, not only unit tests or static screenshots.

## 6. Phase 5 — Assembly and quality checks

- Produce a vertical 1080 × 1920 H.264 MP4 with narration and subtitles.
- Use FFmpeg as the proven assembly and encoding foundation. Evaluate MoviePy only if it supplies a demonstrated capability that the existing FFmpeg path cannot provide; avoid duplicate assembly implementations.
- Preserve the repository's existing output contract and fail-closed quality checks.
- Require measured checks for duration, dimensions, frame rate, audio, subtitles and valid video output.
- The target runtime is approximately 45 seconds and must remain within the existing YouTube Shorts duration constraints.

## 7. Phase 6 — Scheduling and YouTube delivery

- Add the requested daily orchestration only after timezone, concurrency, duplicate protection and failure handling are settled.
- Each scheduled run must derive its niche from the intended local-time slot, not rely on an ambiguous UTC hour.
- Reuse the existing YouTube uploader and approval safeguards where possible.
- The proposal requests Public YouTube Shorts uploads. This is a change from the repository's existing owner-approval/private-upload safeguard. Public auto-upload is **not authorised by this document** and must remain disabled until the owner explicitly approves that change after reviewing the complete workflow and safeguards.
- Load Tavily, DeepSeek, Pollinations and YouTube credentials only from GitHub Secrets/environment variables. Never commit or print secrets.

## 8. Proposed code organisation and integration boundary

The proposal requests a dedicated `stickman_pipeline/` subfolder and explicitly prohibits breaking existing features.

The location is settled: the requested dedicated package is the repository-root `stickman_pipeline/`. It owns channel-level orchestration and adapters only. The existing Engine V2 remains under `scripts/stickman/`, with `scripts/stickman/pipeline.py` as the sole render/QC orchestrator. The first tested adapter is `stickman_pipeline/engine_v2.py`; it delegates to Engine V2 and does not duplicate rendering or validation.

Preferred integration principles:
- Preserve the existing topic/script/fact-check and media output contracts where they remain suitable.
- Reuse the existing Stickman Engine V2 renderer, validator, QC and FFmpeg path where they pass the new requirements.
- Keep new niche research, story selection and dual-slot scheduling isolated from unrelated existing workflows.
- Do not overwrite or remove existing workflows, Graphify, approval controls or working features.
- Do not create duplicate entry points or a parallel pipeline merely to satisfy a folder name. If a dedicated `stickman_pipeline/` package is retained, it must be a thin, clearly owned extension that delegates to existing components rather than duplicating them.

## 9. Reconciliation items before implementation

These are engineering checks, not changes to the user's intended creative strategy:

1. Confirm whether the schedule means Nigeria local time (08:00, 12:00, 18:00 WAT) or UTC.
2. Inspect the latest repository state and decide the exact location and ownership of the requested `stickman_pipeline/` folder without duplicating `scripts/stickman/pipeline.py`.
3. Compare direct DeepSeek API use with the existing Wekoya Bridge integration, including current credentials, model availability, cost and free-tier assumptions. Do not silently replace the working integration.
4. Verify current Pollinations Seed-tier endpoint, key handling, `nologo` support, rate limits and free allowance.
5. Verify Edge-TTS availability, voice choice, subtitle timing and reliability in GitHub Actions.
6. Run an isolated PySpine V2 compatibility experiment before deciding whether to adopt it or write a custom rig.
7. Compare MoviePy with the existing FFmpeg assembly and keep only one authoritative assembly path.
8. Reconcile the requested Public auto-upload with the existing manual approval/private-upload safety gate. No public publishing without explicit approval.
9. Confirm that three complete videos per day can fit the repository's actual GitHub Actions minutes, concurrency and free service limits. Do not promise three completed uploads until measured end-to-end runs prove it.

## 10. Approval and change log

- 2026-12-08 — User supplied this dual-niche master architecture. Recorded as a proposal for review; no code, workflow, API, upload or publishing changes were made.
- The user requires every subsequently agreed architecture decision and every completed task to be recorded in this GitHub project documentation.


## 11. Implementation record

- 2026-12-08 — Stage 1.2 created the root-level `stickman_pipeline/` package boundary and inventory documentation on `docs/stickman-completion-roadmap`.
- 2026-12-08 — Stage 1.3 added `stickman_pipeline/engine_v2.py` as a thin adapter to the existing Engine V2 orchestrator and `tests/test_stickman_pipeline_adapter.py` with offline delegation tests. See `docs/stickman-stage-1.3-reuse-assessment.md`. GitHub Actions run #446 passed.
- Existing main-branch production files, Graphify, scheduled workflows and private owner-approval upload controls were not modified by these changes.

- 2026-12-08 — Stage 1.5 reconciled the root orchestration package with the existing Engine V2, documented actual main-branch workflow behavior and schedule mismatch, added a dependency-ordered implementation plan and automated contract tests, and expanded CI syntax compilation to include `stickman_pipeline/`. See `docs/stickman-stage-1.5-architecture-plan.md`. GitHub Actions run #449 passed all 160 offline tests.


- 2026-12-08 — Stage 1.6 verified Graphify preservation: the workflow blob SHA is identical on `main` and `docs/stickman-completion-roadmap`; recursive repository trees contain one Graphify workflow and no duplicate Graphify implementation; `docs/GRAPHIFY.md` confirms generated graph data is stored as a 14-day Actions artifact rather than committed. Added offline regression tests and recorded evidence in `docs/stickman-stage-1.6-graphify-audit.md`. GitHub Actions run #450 passed all 165 tests. Graphify workflow itself was not modified.


- 2026-12-08 — Stage 1.7 ledger artifacts and regression tests were committed. Dependency structure and source references were checked through repository reads; the full offline test/CI gate remains pending because no Actions run was triggered for the API-created commit and this runtime could not clone the repository. No production behavior changed.


## Stage 3.3 — Story-driven character actions (in progress)

**Boundary:** Expand the validated scene plan's bounded action vocabulary and render each selected action as a distinct supported pose. This is discrete per-scene action selection, not continuous skeletal animation; continuous frame-by-frame movement belongs to later animation stages.

### Preserve the working foundation
- Keep the Engine V2 schema, validator, deterministic Pillow/FFmpeg renderer, and Wekoya compact-response adapter. Do not create a second renderer or orchestration path.
- Approved narration, scene text, script digest, word timings and audio remain immutable.
- Existing poses include standing, walking, running, sitting, lying, swimming, pointing, celebrating, thinking, explaining, waving, shrugging, crouching, climbing and holding.
- Current interaction actions (`point`, `hold`, `touch`, `present`) currently require a prop target. Stage 3.3 must distinguish ordinary body actions from genuine object interactions.

### Acceptance criteria
1. Define a documented allow-listed story-action vocabulary. No free-form model instructions, executable code, file paths or arbitrary assets.
2. Use one deterministic action-to-pose resolver in the existing renderer.
3. Require a target only for actions that truly need an object (such as hold/touch). Pointing and presenting must also work without a prop; when a target is supplied it must resolve to a prop in that scene.
4. Reject dangling targets and invalid action/target combinations before rendering.
5. Add tests proving each supported action has an intentional, visible result and invalid inputs fail closed.
6. Keep compact model decisions and Python-owned geometry, IDs and layers.
7. Do not change scripts, narration, schedule, pause state, approval gates or upload behavior.
8. Run focused tests and the full offline CI suite. Task 3.3 is complete only when the final implementation commit has passing CI evidence.

### Implementation sequence
A. Lock vocabulary and target semantics in contract tests.
B. Update compact decision schema and Python materialization.
C. Add the single renderer mapping and behavior.
D. Add semantic and visual regression tests.
E. Verify full CI and then reconcile the ledger.

**Safety:** No live Wekoya requests, production dispatch, schedule changes, merge/deploy, YouTube upload or publishing in this task.


## Stage 3.4 — Python-owned geometry, rig transforms and rendering defaults (in progress)

**Boundary:** The model may choose only bounded story-semantic content (background, layout, character presence, expression, action, prop kinds and connector kinds). It cannot supply a character pose, camera/motion mode, coordinates, scale, facing, rotation, layer, prop placement or connector endpoints.

- Compact model decisions no longer include pose/camera/motion fields. Unknown extra keys are rejected by the decision schema.
- Python materialization owns the exact layout coordinate tables, character and prop scale, facing, stable IDs, depth layers, connector endpoints/color and fixed camera/motion defaults.
- The renderer maps the allow-listed action to a supported pose; idle resolves to Python's standing pose. An unmapped action raises a render error rather than falling back to model-provided pose data.
- This is deterministic scene geometry and pose selection, not continuous skeletal animation. Continuous movement remains in the later animation stage.
- Acceptance: contract tests prove forbidden geometry/rig fields are absent; materialization tests prove exact transforms/layers; renderer tests prove deterministic idle and fail-closed action mapping; full offline CI and real MP4 quality gate pass.
- No script/narration/audio/timing changes, live model calls, production dispatch, workflow schedule changes, uploads or publishing.


## Stage 3.6 — Complete schema and action regression coverage

**Status:** Complete — implementation and verification recorded on 2026-12-08.

- Audited the production scene schema against its root, scene, character, prop and connector objects. The existing schema already declared the intended contract, so no duplicate schema or renderer implementation was introduced.
- Expanded `tests/test_stickman_schema.py` to assert the complete field inventory and required/optional status for every object; validate every allow-listed enum value and reject unknown values; exercise all coordinate endpoints, numeric bounds, SHA-256 format, interaction-target and prop-ID patterns, and each scene resource collection's maximum.
- Existing renderer regression coverage already maps every allow-listed story action to a deterministic supported pose and rejects unknown actions. Existing generation and runtime-validator tests cover compact model decisions, target resolution, fail-closed validation and exact approved-script binding.
- Added `docs/stickman-completion-roadmap` to the dedicated Stickman unit-test workflow's push branches. Before this change, the dedicated workflow did not automatically test this branch.
- GitHub Actions Stickman unit-test Run #128 passed on commit `a28dfe6c0e3f4a23bbdad5e0bd982008f7ba6f21`: complete repository pytest suite, 202 passed in 6.80 seconds, plus Stickman module compilation. FFmpeg and DejaVu font installation succeeded. Run: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48165452673
- Make video validation Run #515 passed on the same commit: complete offline unittest suite, 202 passed in 5.115 seconds, including `test_real_mp4_render_passes_stickman_quality_gate`. The separate video-generation job was skipped. Run: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48165452661
- No schema, renderer, script, narration, audio, schedule, production pause, live provider, approval or upload behavior was changed. Graphify remains untouched.



### Final acceptance review and remediation — 2026-12-08

**Remediation status: implemented and verified; Stage 3 exit still awaits explicit owner acceptance.** The two bypasses identified in the initial review are now protected:

- `.github/workflows/wekoya-minimal-probe.yml` now requires a default-false `confirm_live_request` input, exposes approval only when the repository owner dispatches and confirms, and invokes the shared gate before the direct `curl` request.
- `.github/workflows/wekoya-diagnostic.yml` now requires the same default-false, owner-only confirmation. Its Python request client also calls the shared gate immediately before any possible HTTP request, so direct script execution cannot bypass the workflow control.
- The shared gate now uses the project-wide `WEKOYA_LIVE_API_APPROVED=YES` variable. Existing Make video and Stickman comparison workflows and their mocked tests were migrated to the same name.
- Added `tests/test_wekoya_approval_paths.py` for blocked/no-network behavior, one mocked approved request, workflow default/owner checks, and direct script invocation. The direct-entrypoint test caught and led to a fix for Python's different import path when `factcheck.py` is run as a script.
- GitHub Actions Stickman unit-test Run #139 passed the full repository pytest suite: 212 passed in 6.62 seconds; FFmpeg/font installation and Stickman compileall passed. Run: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48177068657
- Make video validation Run #529 passed the full offline unittest suite: 212 passed in 6.295 seconds, including the new approval-path tests; compileall passed and the separate video-generation job was skipped. Run: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48177068740
- No live Wekoya request, production video generation, schedule change, upload or publishing was executed. Stage 3 remains `in_progress` pending the owner's explicit stage-exit approval.

## Stage 3.7 — Explicit approval for live Wekoya requests

**Status:** Complete — implementation and offline verification recorded on 2026-12-08.

- Added `scripts/stickman/live_approval.py` as the single fail-closed approval check. Every protected live Wekoya request path requires the exact environment value `WEKOYA_LIVE_API_APPROVED=YES`; missing, blank, or alternate values are rejected before network access.
- Applied the guard to the one-shot model probe and comparison (`scripts/stickman/model_test.py`), production scene generation (`scripts/stickman/scene_generate.py`), the production-path benchmark (`scripts/stickman/scene_benchmark.py`), and the Wekoya fact-check request in `scripts/factcheck.py`. Fact-check approval is checked immediately before the request loop.
- Added required, default-false manual confirmation inputs to all Wekoya comparison workflows, Make video, Wekoya minimal probe, and Wekoya diagnostic. GitHub Actions only supplies the approval environment value when the repository owner manually dispatches the workflow and confirms the input. The Make video workflow checks this before paid work begins. Automatic/non-manual events cannot set the approval value.
- Added `tests/test_stickman_live_approval.py` and `tests/test_wekoya_approval_paths.py`; migrated existing mocked model, benchmark and scene-generation tests to the shared approval variable. Tests cover blocked requests with zero network calls, one approved mocked fact-check request, default-false/owner-only workflow controls, direct script execution, and rejection of ambiguous approval values.
- Existing one-request/no-retry behavior, request timeouts, secret environment handling, sanitized diagnostics, the production pause, and private owner-approved upload safeguards remain intact.
- GitHub Actions Stickman unit-test Run #135 passed on implementation commit `0ccab60dbbfe254c9e304e558cadcc3d0b3335af`: 207 tests passed in 6.45 seconds; FFmpeg/font installation and Stickman compileall passed. Run: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48171989389
- Make video validation Run #523 passed on the same commit: compileall and all 207 offline unittest tests passed in 5.614 seconds. The video-generation job was skipped. Run: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48171989429
- No live Wekoya request, production video generation, schedule change, upload or publishing was executed. Graphify remains untouched.
- Remediation verification: Stickman unit-test Run #139 passed 212 pytest tests in 6.62 seconds and compileall; Make video validation Run #529 passed 212 offline unittest tests in 6.295 seconds and compileall, with video generation skipped. Runs: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48177068657 and https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48177068740.
- Stage 3 remains `in_progress` until the owner explicitly approves the Stage 3 exit gate; Tasks 3.1–3.7 are complete.


## Stage 4.1 implementation record — Pollinations provider verification

**Complete, 9 December 2026.** Public endpoint, authentication, model-catalog pricing/limits and Terms of Service verified in [Stage 4.1 provider research](stickman-stage-4.1-pollinations-verification.md). Contract tests and full offline validation passed in Make video Run #542 (219 tests, compileall, real MP4 render/QC): https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48241796919. The current public docs do not establish a fixed/unlimited Seed-tier free quota; `nologo=true` is not documented. The actual account balance/key budget and chosen model's current price/licence remain owner-verified prerequisites before any live image call. No credential or live request was used. Stage 4 overall remains in progress.

## Stage 4.2 implementation record — Pollinations credential boundary

Repository-side credential handling is implemented in `scripts/stickman/pollinations_credentials.py`: it reads `POLLINATIONS_API_KEY`, accepts only a server-side `sk_` value, and fails closed for missing, blank or invalid configuration without revealing the value. Offline coverage is in `tests/test_pollinations_credentials.py`. Exact owner-only GitHub Secret setup is documented in [Stage 4.2 credential setup](stickman-stage-4.2-pollinations-credentials.md). The actual repository Secret remains an owner action because its value must be entered through GitHub's protected Settings interface; no credential was supplied or inspected. No provider client, live call, credit spend or production workflow change was made.
