# Stage 1.4 — Branch and pull-request reuse audit

**Status:** COMPLETE — repository branch and PR inventory fetched and cross-checked against main.
**Repository:** promiseoluo66-cmyk/amazing-facts-shorts
**Audit date:** 8 December 2026
**Read-only:** No branch was merged, rebased, deleted or closed.

## 1. Branch inventory

GitHub returned 43 branch names in the repository search result. Complete branch-name inventory at audit time:

- add-isolated-wekoya-diagnostic
- chore/enable-minimax-batched-dispatch
- chore/enable-minimax-diagnostic-dispatch
- chore/enable-stickman-model-dispatch
- chore/enable-stickman-unit-test-dispatch
- chore/remove-gonka-from-current-main
- chore/wekoya-script-generator
- chore/wekoya-stickman-v2-migration
- cloudflare-vision-footage-review
- diagnose-groq-curl-versus-python
- diagnose-groq-vision
- docs/stickman-completion-roadmap
- feat/graphify-knowledge-graph
- fix/deepseek-only-script-generation
- fix/factcheck-diagnostic-regression-tests
- fix/factcheck-use-python-urllib
- fix/groq-1010-client-identification
- fix/manual-script-auto-research
- fix/minimax-scene-diagnostic
- fix/stickman-compound-word-timings
- fix/stickman-connector-link-safety
- fix/stickman-enum-normalization
- fix/stickman-render-diagnostics-telegram
- fix/wekoya-deepseek-json-output
- fix/wekoya-factcheck-key-and-error-diagnostics
- fix/wekoya-probe-curl-transport
- fix/wekoya-request-validation-diagnostics
- fix/wekoya-single-line-json-body
- fix-script-wording-and-optional-video-save
- groq-rate-limit-aware-retry
- improve-factcheck-diagnostics
- integrate/stickman-engine-2
- integrate/stickman-production-default
- integration/stickman-v2-production
- main
- remove-cloudflare-restore-groq-strict
- remove-groq-completely
- scene-generation-v2
- stickman-engine
- test/manual-script-generator-tests
- trial/one-video-no-groq-clip-check
- video-enhancement-preview
- wekoya-minimal-probe

## 2. Open pull requests

### PR #38 — Harden the complete Stickman video-generation input contract
- State: open; draft: true
- Link: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/pull/38
- Review submissions: none found; inline review threads: none found.
- Audit decision: High-value Stickman scene-plan/renderer contract-hardening candidate. Keep open; review exact diff and CI before integration.

### PR #17 — Permanently remove Gonka and migrate automation to Wekoya
- State: open; draft: true
- Link: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/pull/17
- Review submissions: none found; inline review threads: none found.
- Audit decision: Potential Wekoya migration reference, but draft and targeted at chore/wekoya-stickman-v2-migration. Do not merge wholesale or delete secrets based on this PR.

### PR #9 — Make Groq retries respect rate-limit reset headers
- State: open; draft: true
- Link: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/pull/9
- Review submissions: none found; inline review threads: none found.
- Audit decision: Obsolete Groq retry work. Do not reuse; current project direction excludes Groq.

### PR #1 — Add lightweight FFmpeg footage enhancement
- State: open; draft: true
- Link: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/pull/1
- Review submissions: none found; inline review threads: none found.
- Audit decision: Legacy stock-footage enhancement. Pixabay path is paused; do not reintroduce it into the Stickman pipeline.

## 3. Relevant branch comparisons with main

| Branch | Ahead | Behind | Status | Decision |
|---|---:|---:|---|---|
| integrate/stickman-engine-2 | 13 | 70 | Diverged | Historical source for Engine V2 files/tests; current main already has the engine. Do not merge wholesale. |
| integrate/stickman-production-default | 13 | 17 | Diverged | Contains schedule/workflow/picker edits. Audit individual commits only; current main has subsequent production changes. |
| integration/stickman-v2-production | 8 | 49 | Diverged | Older engine-selector/workflow experiment; do not reintroduce without a demonstrated missing capability. |
| stickman-engine | 93 | 88 | Diverged | Contains legacy model/benchmark and provider-specific experiments. Do not merge wholesale. |
| scene-generation-v2 | 130 | 88 | Diverged | Contains scene generation, renderer, schemas and tests now present on main. Historical reference only. |
| chore/wekoya-stickman-v2-migration | 9 | 41 | Diverged | Wekoya benchmark/scene-generation migration reference; PR #17 remains draft. Review individual deltas only. |
| feat/graphify-knowledge-graph | 3 | 88 | Diverged | Graphify is already present on main. Preserve current workflow; no duplicate integration. |
| docs/stickman-completion-roadmap | 16 | 0 | Ahead | Current planning/adapter branch. |
| fix/stickman-compound-word-timings | 2 | 5 | Diverged | Fix already represented by merged PR #37; no cherry-pick needed. |
| fix/stickman-connector-link-safety | 2 | 37 | Diverged | Historical safety patch; verify main before considering any missing detail. |
| fix/stickman-enum-normalization | 5 | 2 | Diverged | Useful historical enum-normalization work; compare current main/tests before selective reuse. |
| fix/stickman-render-diagnostics-telegram | 8 | 6 | Diverged | Diagnostics work represented by merged PR #36; no cherry-pick needed. |

Commit ahead/behind figures are not quality scores. Diverged branches must not be merged wholesale.

## 4. Already integrated work — do not duplicate

- PR #35 connected Stickman Engine V2 to production and preserved fact-checking, Piper narration, QC and owner approval.
- PR #36 improved renderer diagnostics and Telegram configuration.
- PR #37 fixed narration compound-word timing.
- Graphify is already integrated on main.
- Engine V2 schema, renderer, validation, QC and pipeline are already present on main.

These PRs were found as merged. Their capabilities are existing project functionality, not new work to recreate.

## 5. Reuse decisions

1. Use current main as production baseline. The dedicated package branch remains a documentation/adapter branch pending explicit integration review.
2. PR #38 is the strongest remaining Stickman candidate. Its scene-plan/renderer contract hardening and broad regression tests are directly relevant. It remains draft with no submitted review or inline review threads; check its CI before integration.
3. PR #17 is a Wekoya migration candidate only. Its base/target branch and exact diff matter; it is not permission for wholesale migration or secret deletion.
4. Do not revive Groq PR #9.
5. Do not revive PR #1 stock-footage enhancement. The legacy Pixabay path is paused.
6. Do not copy Graphify from its old branch; main already contains it.
7. No cherry-pick is required for PR #36 or #37 because their changes are already merged.
8. Keep root-level stickman_pipeline adapter thin; scripts/stickman/pipeline.py remains authoritative.

## 6. Validation and boundaries

- Branch inventory and open PR search completed.
- Selected relevant branches compared against main using GitHub compare.
- Open PR review submissions and inline review threads checked; none found on the four open PRs.
- No merge, PR closure, rebase, cherry-pick, secret access/change, production workflow run, provider call, video render or upload was performed.
- This stage is an inventory/reuse audit; it does not certify every historical branch's test suite.

## 7. Exit criteria

- [x] Branch inventory captured.
- [x] Open PRs listed and classified.
- [x] Relevant historical branches compared with main.
- [x] Already-merged work identified to prevent duplication.
- [x] Reuse and non-reuse decisions documented.
- [x] No unapproved merge or destructive action performed.

**Next:** Stage 1.5 — consolidate architecture decisions into the implementation plan and dependency order. Keep PR #38 as a separately reviewed candidate; do not merge it automatically.