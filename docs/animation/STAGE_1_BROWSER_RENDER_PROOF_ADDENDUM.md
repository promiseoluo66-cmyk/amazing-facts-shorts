# Stage 1 — Browser Render Proof Addendum

**Date:** 2026-12-11  
**Status:** Partial render proof passed; Stage 1 remains IN PROGRESS.  
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Test branch:** `experiment/stage1-render-proof`  
**Initial browser proof:** [Run 48760107511](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48760107511)  
**Four-view browser proof:** [Run 48782636596](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48782636596)  
**Four-view workflow commit:** `47b747b9776454a3a867472c840befc37796c022`

## What passed

The isolated GitHub Actions job completed with conclusion `success`. All 12 main workflow steps passed:

1. Checkout isolated branch.
2. Set up Node.js 22.
3. Set up Python 3.12.
4. Verify Source 3 archive SHA-256.
5. Extract and inventory the archive.
6. Validate JavaScript and Python syntax.
7. Install pinned Playwright 1.65.2 and Three.js 0.160.0, plus Chromium.
8. Install FFmpeg/ffprobe.
9. Render the character sheet in Chromium.
10. Render 30 frames through the supplied browser renderer.
11. Assemble the frames into an MP4.
12. Upload proof artifacts.

The archive checksum matched the expected SHA-256:
`88a5090076f9b2e3486776d996ef243727ee10d61ba827366cd8fc1a92fc40e7`.

## MP4 verification

The downloaded artifact was independently inspected with ffprobe:

| Property | Verified result |
|---|---|
| Video codec | H.264 |
| Width × height | 1080 × 1920 |
| Frame rate | 30/1 (30 FPS) |
| Frame count | 30 |
| Duration | 1.000 seconds |
| File size | 177,916 bytes |

All 30 JPEG frames were present. Pixel comparisons between the first frame and subsequent frames found image differences, confirming the sequence is not a set of byte-identical/static frames. The contact sheet was also visually inspected. It shows the MANJHI_Y character in the environment with visible pose/prop changes, but this is only a short technical sample; it is not evidence of a polished or sufficiently varied walking/action cycle.

## Artifacts

GitHub Actions artifact:
- Name: `stage1-browser-render-proof`
- Artifact ID: `16510906459`
- ZIP size: `6,644,583` bytes
- SHA-256: `5c339d5e87408045a289bbc00f5259bfb9cb3f0fc47a3ef10ab7031c4610c1ce`
- Retention expiry reported by GitHub: 2026-12-18 10:07 UTC

The ZIP contains the character-sheet PNG, 30 rendered JPEG frames, MP4 preview and MP4 metadata.

## Important limits / outstanding gates

- This is a 1-second / 30-frame rendering proof, not the full 41.8-second example story.
- The MP4 contains a video stream only; voice, music and sound effects were not part of this test.
- The current source still provides dedicated front and side drawing functions only. Three-quarter and back views are not implemented.
- No full-body turnaround sheet or view-transition test has passed.
- No complete walk/run/turn/sit/action acceptance test has passed.
- No full audio mixing or voice synchronisation test has passed.
- No production-quality QA or multi-topic test has passed.
- Render timing/resource measurements for a full-length story and three videos per day have not been established.
- The workflow uses a standard GitHub-hosted `ubuntu-latest` runner. This proves this test configuration ran there; it does not establish the recurring production workload's free-limit feasibility.

## Decision

The previous audit's statement that browser/Three.js rendering and MP4 assembly were unverified is superseded by this addendum: a clean GitHub Actions browser render and one-second MP4 proof have now passed.

Do not mark Stage 1 complete. Keep the audit and project ledger open until the remaining view, motion, audio, licensing/dependency, full-length performance and acceptance checks are completed. Do not merge this experiment branch or change the main branch as part of this proof.


## 12. Four-view browser fixture proof — 2026-12-11

The four-view test fixture initially failed because the workflow attempted to open `ENGINE/web/turnaround.html`, while the fixture was stored at `tests/animation-stage1/turnaround.html`. The page also set `window.done` but the supplied renderer waits for `window.ready`.

A regression test was added first and run in GitHub Actions. It failed on the missing readiness signal and missing workflow staging command. The fix then:
- Added `window.ready = true` to the fixture.
- Copied the fixture into `$ENGINE/web/turnaround.html` before launching the renderer, so its relative imports `./toon.js` and `./castdefs.js` resolve.
- Changed the renderer argument to the relative page name `turnaround.html`.
- Kept the regression test in the workflow.

### Verified result

- Workflow run: [48782636596](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48782636596)
- Workflow conclusion: SUCCESS.
- Regression fixture tests: PASS.
- Source archive SHA-256 check: PASS.
- JavaScript/Python syntax checks: PASS.
- Character-sheet Chromium render: PASS.
- Four-view turnaround Chromium render: PASS.
- 30-frame animation render and MP4 assembly: PASS.
- Artifact upload: PASS.

Downloaded artifact:
- Name: `stage1-four-view-render-proof.zip`
- GitHub artifact ID: `16520718064`
- Size: 6,785,089 bytes
- SHA-256: `1430ae42115cb1281bc4262ac4420f990c9f9cf31b9a2a3aa02760305aaa8a8c`
- Expires: 2026-12-18 12:29:57 UTC.
- Includes `MANJHI_Y-four-view-turnaround.png`, the character sheet, 30 JPEG frames, a 1-second MP4 and metadata.

The turnaround PNG was opened and visually inspected. It shows labelled front, three-quarter, side and back panels with the same turban palette, cream outfit and character proportions. This proves the test harness can render four labelled drawing variants. It does **not** prove the three-quarter drawing is a fully modelled perspective view: the current test implementation horizontally compresses the front drawing. The back view is a procedural rear-head overlay on the shared body drawing and still needs refinement.

### Scope clarification

The four-view drawing functions are currently applied by `tests/animation-stage1/apply-four-view.py` to the extracted Source 3 test copy during CI. The original ZIP archive and the production renderer files in the repository have not yet been replaced by a packaged, permanent engine update. This is an isolated proof-of-concept, not production integration. No main-branch changes or merge were made.

### MP4 verification for this run

Independent ffprobe inspection of the downloaded MP4 reported:
- Codec: H.264
- Dimensions: 1080 × 1920
- Frame rate: 30/1
- Frames: 30
- Duration: 1.000 seconds
- Size: 177,860 bytes

### Remaining Stage 1/engine gates

- Improve the three-quarter drawing into a genuinely view-aware perspective construction.
- Refine the back view, especially rear clothing/headwear details.
- Package the tested functions into the maintained engine source rather than only applying them in CI.
- Add view-transition tests and validate identity from multiple directions.
- Test continuous walk/run/turn/gesture cycles.
- Test narration, music, SFX and audio synchronisation.
- Test a longer story render and measure runtime/resources.
- Finish dependency and third-party licence review.

**Decision:** the four-view browser fixture now renders successfully, but Stage 1 remains IN PROGRESS and the four-view feature is not production-ready.


## 13. Maintained four-view engine integration — 2026-12-11

The four-view implementation is now present in a maintained engine source tree rather than existing only as a temporary CI-modified extraction.

### Source integration

- Maintained engine path: `animation_engine/source3/engine/`.
- Character drawing additions: `animation_engine/source3/engine/web/cast.js` exports `bodyThreeQuarterX` and `bodyBackX`.
- View dispatch: `animation_engine/source3/engine/web/main.js` maps `front`, `threeQuarter`, `side` and `back` to the corresponding drawing functions.
- Combined drawing module: `animation_engine/source3/engine/web/toon.js`.
- The original user-supplied ZIP remains unchanged at `tests/animation-stage1/cartoon-audio-short111 (1).zip`.
- The maintained copy was bootstrapped from the archive only when the maintained directory did not exist. Subsequent workflow runs select the committed engine directory directly and do not execute the patch script.

### Verification

- Maintained-engine workflow run: [48784258994](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48784258994).
- Workflow conclusion: SUCCESS.
- Archive SHA-256 verification: PASS.
- Maintained engine four-view contract tests: PASS.
- JavaScript syntax checks: PASS.
- Python syntax checks: PASS.
- Playwright/Chromium character-sheet render: PASS.
- Four-view turnaround render from the maintained engine path: PASS.
- 30 animation frames rendered from the maintained engine path: PASS.
- MP4 technical checks (1080 × 1920, 30 FPS, 1 second): PASS.
- Artifact upload: PASS.
- Maintained engine bootstrap commit: `5ba6b5cc097d8c9d8faa599d9750a9170aca38d9`.

Artifact:
- Name: `stage1-maintained-engine-render-proof`
- ID: `16521859852`
- SHA-256: `75fdd1f96815b7062155c14824eea4072d9b2ce8fb5d2a567769d429cb63afac`
- Expiry: 2026-12-18 12:41 UTC.

Generated Python bytecode files were identified in the initial vendor commit and removed in follow-up cleanup commits. They are not source files and are not part of the maintained engine deliverable.

### Important remaining proof

This successful run bootstrapped the maintained directory from the archive and then rendered from that directory in the same run. A separate subsequent run must still verify that the workflow reads the already-committed engine directly, with no archive patch step. That follow-up is pending.

The current three-quarter view remains a horizontally compressed front drawing; the back view is a procedural rear-head overlay. The code is now maintained, but these drawings are prototypes and do not yet meet the full visual quality/identity-transition acceptance bar.

**Decision:** the code is now packaged in the isolated branch's maintained engine source tree. Stage 1 remains IN PROGRESS until a clean subsequent run verifies direct-source use, view quality and transitions are improved, and the remaining motion, audio, dependency/licence and production acceptance checks are completed. Main remains untouched; no merge has occurred.
