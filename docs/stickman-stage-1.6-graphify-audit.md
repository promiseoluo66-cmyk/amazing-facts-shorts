# Stage 1.6 — Graphify preservation audit

**Status:** COMPLETE — repository structure, workflow contract and CI regression tests verified. GitHub Actions run #450 passed all 165 tests.  
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Audit branch:** `docs/stickman-completion-roadmap`  
**Production comparison:** `main`  
**Scope:** Verify Graphify is unchanged and is not duplicated. This stage does not modify Graphify or trigger a Graphify build.

## 1. Workflow identity

The exact tracked workflow is `.github/workflows/graphify.yml`.

| Check | Result |
|---|---|
| `main` blob SHA | `acffa33e9d432275b5b638f1d8c41392cc194aba` |
| Audit branch blob SHA | `acffa33e9d432275b5b638f1d8c41392cc194aba` |
| File content comparison | Identical |
| Graphify-named workflow files | 1 on each branch |
| Graphify-named tracked paths in full repository tree | `.github/workflows/graphify.yml`, `docs/GRAPHIFY.md` |
| Duplicate Graphify implementation/workflow found | No |
| Graphify workflow edits in Stage 1.6 | 0 |

The matching Git blob SHA establishes that the workflow content is identical between the production baseline and the audit branch.

## 2. Existing workflow behavior verified

The preserved workflow still has:
- Manual execution through `workflow_dispatch`.
- Weekly refresh on Monday at 03:17 UTC.
- Push and pull-request triggers targeting `main`, with relevant source/documentation path filters.
- `contents: read` permissions.
- `GRAPHIFY_BACKEND=none` and the official CLI in code-only mode.
- Validation that `graphify-out/graph.json` exists and parses as a JSON object.
- Upload of `graphify-out/` as a GitHub Actions artifact, retained for 14 days.

No provider API key is required by this workflow. The Graphify documentation confirms that generated graph output is delivered as an Actions artifact rather than committed into the source tree.

## 3. Duplicate and repository-tree audit

A recursive Git tree comparison was performed for both `main` and `docs/stickman-completion-roadmap`. Both trees contain exactly these two Graphify-named paths:
1. `.github/workflows/graphify.yml`
2. `docs/GRAPHIFY.md`

The workflow directory contains 23 workflow files on each branch, with exactly one Graphify workflow. The only workflow-file difference in the directory is the expected Stage 1.5 update to `make-video.yml`; Graphify's blob SHA is unchanged.

## 4. Automated regression protection

Added `tests/test_graphify_preservation.py` with five offline tests:
1. Exactly one Graphify workflow file exists.
2. Manual, weekly and main-branch change triggers remain present.
3. Code-only mode and read-only permissions remain in place, with no Wekoya/OpenAI secret references.
4. Graph JSON validation and 14-day artifact upload remain present.
5. The retrieval documentation continues to describe Actions artifact access and non-committed generated output.

These tests read repository files only. They do not install Graphify, invoke external APIs, trigger a Graphify run, or consume provider credits.

## 5. Files changed in this stage

- Added `docs/stickman-stage-1.6-graphify-audit.md` — this evidence report.
- Added `tests/test_graphify_preservation.py` — offline regression tests.
- Updated `docs/stickman-engine.md` — Stage 1.6 checklist and implementation note.
- Updated `docs/stickman-master-architecture.md` — Stage 1.6 implementation record.
- Updated `stickman_pipeline/implementation_plan.json` — machine-readable audit result and evidence pointer.

**Not changed:** `.github/workflows/graphify.yml`, `docs/GRAPHIFY.md`, Graphify configuration, Graphify outputs, production schedule, provider integrations, upload workflows and publishing controls.

## 6. Verification boundary

The preservation audit itself is verified by GitHub blob identity, full-tree inspection and the five deterministic offline regression checks. GitHub Actions run #450 passed all 165 offline tests in 6.545 seconds (`OK`), including all five new Graphify preservation tests. Syntax compilation, dependency installation and FFmpeg/font setup also passed. The production video job was skipped as intended. A Graphify workflow execution was deliberately not required for this preservation-only stage.


**CI evidence:** [GitHub Actions run #450](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48048996847) — success, commit `c1c933842a8b087d86cdc84ac222d823fc57f78d`.
