# Stage 6.1 — Branch integration audit

Date: 2026-12-02
Repository: `promiseoluo66-cmyk/amazing-facts-shorts`
Audit branch: `scene-generation-v2`
No merge, rebase, production dispatch, live model call, or publishing was performed.

## Branch state (GitHub compare API)

- `main` current head: `17abbe9df2a86ae58db0a6441d353c8a7ba17967` (Job run-290 result, 2026-12-02).
- `scene-generation-v2` current head at audit: `8211469a0a766cf9d0b8a286897f31de02dec61f` (Stage 5 plan/final regression record).
- Common ancestor: `45e8ad7c5ed0c68f4d9375dbc9a37f08d42cf173`.
- Branches are **diverged**: 128 commits on the Stickman branch after the merge base; 18 commits on main after the merge base. This is not a fast-forward integration.
- The compare API reports the final tree's changed-file set, but does not provide a conflict-resolution preview. A merge/rebase conflict-free claim cannot be made from this audit.

## Stickman branch payload

The branch adds the isolated Engine 2 implementation and documentation: scene contract/schema, script-bound validation, scene generation and model diagnostics, deterministic Pillow/FFmpeg renderer, pipeline and media QC, test suite, requirements, routing config, design/spec/plan documents, manual benchmark and offline test workflows.

The branch changes `.github/workflows/make-video.yml` by adding a read-only validation-job permission and installing Stickman dependencies plus FFmpeg/fonts so the actual MP4 integration test executes. The production video job remains dispatch-only; this audit did not dispatch it.

## Main-only changes to preserve

The main-side comparison includes the Graphify code-map workflow and `docs/GRAPHIFY.md`, a different Stickman unit-test workflow revision, a manual `stickman-model-comparison.yml`, analytics/topic updates, recent generated run records and outputs, and removal of several old footage outputs.

Do not replace or roll back main's Graphify integration or current automation/topic/output records while integrating Engine 2. Graphify is a separate main-branch capability and should remain intact.

## Overlap / integration hazards

1. **Stickman test workflow overlap:** both branches have `.github/workflows/stickman-unit-tests.yml`, but their path filters and test setup differ. Main's version targets the earlier model/benchmark tests; the Engine 2 branch version includes scene generation, renderer, QC, pipeline, Pillow and FFmpeg integration. Preserve the comprehensive branch workflow after reviewing main's latest test changes; do not blindly overwrite either version.
2. **Manual model workflow overlap:** main has `stickman-model-comparison.yml` (smoke diagnostics); the branch has `stickman-scene-benchmark.yml` (scene-plan benchmark). Both use the same concurrency group and make live provider requests. Keep these manual-only, review names/intent and dispatch boundaries, and never run both as an integration test. No model request was made for this audit.
3. **Production workflow protection:** main's Make validation job currently lacks the branch's `contents: read` job permission and FFmpeg/font setup. The branch's eight-line workflow improvement is intentional and must not be lost. Preserve the existing video job's dispatch gate and human approval/publishing protections.
4. **Routing:** `data/engine_routing.json` exists on the Stickman branch and explicitly fixes `default_engine: stock_footage`; the path is absent on main. Do not change production routing to JSON animation as part of integration.
5. **Generated outputs:** main has newer topic, analytics and run-result files; the Stickman branch has older snapshots. These are workflow data, not Engine 2 source. Do not bulk-copy branch snapshots over main's current generated records.

## Verification evidence

The latest recorded Stage 5 offline GitHub Actions run is [#46727112660](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/46727112660), on the completed Stage 5 code: **106 tests passed, zero skipped**, including the real FFmpeg MP4 render → QC integration test; Python compile passed. The production video job was skipped as intended. No AI/API credits, Telegram delivery or YouTube upload were used.

This audit itself was a read-only GitHub inspection followed by this report commit on `scene-generation-v2`. It did not modify application code or production settings.

## Decision

**Do not merge or rebase yet.** The branch is substantially behind current main and has meaningful overlapping workflow files plus unrelated generated data. Next integration step should be a separately approved, carefully scoped PR or controlled integration commit that:
- keeps main's Graphify workflow/docs and latest automation data;
- carries over the Engine 2 source/tests/docs and the Make validation improvements;
- reconciles the overlapping Stickman workflows and test path filters;
- keeps stock-footage default and all live-model/production dispatch gates;
- runs the full offline suite against the integrated tree before any production decision.
