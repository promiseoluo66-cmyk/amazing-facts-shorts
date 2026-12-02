# Stage 6.2 — Safe Engine 2 integration plan

> **For agentic workers:** Use the Superpowers executing-plans skill to carry out this plan task-by-task. Do not execute integration until the owner explicitly approves the integration operation.
>
> **Goal:** Prepare a safe, reviewable path to bring the completed Stickman Engine 2 from `scene-generation-v2` into current `main` without losing newer automation or Graphify work.
>
> **Architecture:** Build a clean integration branch from the verified current `main` head and transfer only the audited Engine 2 source, tests, specs and intended workflow changes. Avoid merging the full diverged feature history. Resolve workflow overlaps in that branch, run the full offline regression suite, then offer a PR for human review.
>
> **Tech Stack:** GitHub branches/PR, Python, pytest, Pillow, FFmpeg, GitHub Actions.
>
> **Spec:** `docs/superpowers/plans/2026-12-02-stage-6-1-branch-integration-audit.md`
>
> ## Global constraints
>
> - Do not merge or rebase `scene-generation-v2` directly into `main`.
> - Do not overwrite main's Graphify workflow/docs, latest analytics/topic records, generated run records, or output state.
> - Keep `data/engine_routing.json` at `default_engine: stock_footage`.
> - Preserve production Make-video's manual video dispatch gate and existing human review/publishing controls.
> - Keep all live model/provider diagnostics manual-only; no model calls or credits during integration.
> - No YouTube upload, Telegram delivery, deployment, or production routing switch.
> - Never force-push. No final merge without separate explicit approval.
>
> ## Reviewed approaches
>
> 1. **Merge the diverged feature branch directly:** rejected. Current compare is 129 commits ahead and 18 behind; this risks dragging branch history and conflicting main-side changes.
> 2. **Merge main into the feature branch, then PR:** rejected as the first integration route. It mixes reconciliation with the feature history and creates a large review surface.
> 3. **Recommended — clean integration branch from main, selectively transplant audited files:** keeps main history and its newer unrelated work; reviewers see the actual Engine 2 payload and explicit workflow reconciliation. This is the plan.
>
> ## Integration branch proposal
>
> Proposed branch name: `integrate/stickman-engine-2`.
>
> Create it from the freshly fetched current `main` head only after explicit approval to create the branch. The source snapshot is `scene-generation-v2` at the current verified tip; re-check both refs immediately before starting.
>
> ## File disposition
>
> **Port from the feature branch (review current source before copy):**
>
> - `data/engine_routing.json`
> - `docs/stickman-engine.md`
> - `docs/superpowers/plans/2026-12-01-scene-generation-v2.md`
> - `docs/superpowers/plans/2026-12-01-stickman-rendering-qa.md`
> - `docs/superpowers/specs/2026-12-01-scene-generation-v2-design.md`
> - `requirements-stickman.txt`
> - `scripts/stickman/**`
> - `tests/test_stickman_*.py`
>
> **Reconcile manually; do not blind-copy:**
>
> - `.github/workflows/stickman-unit-tests.yml`: preserve current main workflow intent, add branch's complete scene/render/pipeline/QC coverage, FFmpeg/fonts and correct path filters. Keep read-only permissions and trigger restrictions.
> - `.github/workflows/make-video.yml`: apply only the branch's validation-job changes (read-only job permission, Stickman test dependency and FFmpeg/font install). Preserve main's current video job, pause checks, output handling, Telegram flow and production gate.
> - `.github/workflows/stickman-model-comparison.yml` (main) and `.github/workflows/stickman-scene-benchmark.yml` (feature): retain separate purpose-specific manual workflows only if both are still useful; clarify names, prevent accidental parallel provider runs, and never add push/scheduled production triggers.
>
> **Keep main's current versions; do not port stale feature snapshots:**
>
> - Graphify workflow and `docs/GRAPHIFY.md`
> - latest topic/analytics files, run records and generated outputs
> - main-only cleanup/deletion of old output files
> - any unrelated main changes not required by Engine 2
>
> ## Task-by-task execution checklist
>
> ### Task 1 — Freeze and verify source refs
>
> - [ ] Fetch latest `main` and `scene-generation-v2` refs.
> - [ ] Confirm feature commit contains Stage 5 completion and Stage 6.1 audit.
> - [ ] Re-run GitHub compare and save its exact base/head SHAs in integration notes.
> - [ ] Stop if either branch moved unexpectedly; update this plan before proceeding.
>
> ### Task 2 — Create isolated integration branch
>
> - [ ] Only after explicit owner approval, create `integrate/stickman-engine-2` from the captured main SHA.
> - [ ] Confirm branch parent equals that main SHA; no main changes applied yet.
>
> ### Task 3 — Transplant Engine 2 source and tests
>
> - [ ] Port the listed Engine 2 source, tests, requirements and documentation.
> - [ ] Do not import or copy generated output snapshots.
> - [ ] Review staged diff and ensure Graphify/main-only files are untouched.
>
> ### Task 4 — Reconcile workflow files
>
> - [ ] Rebuild the Stickman unit-test workflow using current main context plus tested Stage 5 test setup.
> - [ ] Patch Make-video validation only; compare full video job before/after and confirm production gate unchanged.
> - [ ] Review manual model workflow concurrency and trigger boundaries; no live dispatch.
> - [ ] Inspect YAML syntax and GitHub Actions expressions.
>
> ### Task 5 — Offline integration verification
>
> - [ ] Install project test dependencies and FFmpeg/fonts in a clean GitHub Actions runner.
> - [ ] Run `python -m pytest -q`; require zero failures and zero skips for the real MP4 render/QC integration test.
> - [ ] Run `python -m compileall -q scripts/stickman scripts tests`.
> - [ ] Verify routing JSON parses and default remains `stock_footage`.
> - [ ] Verify production video job remains dispatch-only and no model/Telegram/YouTube step ran.
> - [ ] Inspect resulting MP4 test fixture and quality JSON from the offline integration test.
>
> ### Task 6 — Review and PR preparation
>
> - [ ] Inspect complete diff against current main, not against feature branch.
> - [ ] Confirm no unrelated generated files, secrets, or credentials.
> - [ ] Record test run URL, exact commit SHA, changed files and remaining risks.
> - [ ] Create a draft PR only after explicit approval to create/push the integration branch and PR.
> - [ ] Do not merge until the owner separately approves.
>
> ## Acceptance criteria
>
> - Main's Graphify and latest automation data remain intact.
> - Engine 2 source, tests and docs are included.
> - Make-video changes are limited to offline validation setup.
> - Stock footage remains the default.
> - No live AI requests, provider credits, Telegram delivery, YouTube upload or production dispatch.
> - Fresh integrated offline tests pass, including actual MP4 rendering and QC.
> - PR diff is scoped, readable and based on current main.
>
> ## Current task outcome
>
> This document is the implementation of Stage 6.2's integration plan. It is not authorization to create the integration branch, push it, open a PR, or merge. Those external repository actions remain gated on explicit approval.
