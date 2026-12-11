# Stage 1 — Browser Render Proof Addendum

**Date:** 2026-12-11  
**Status:** Partial render proof passed; Stage 1 remains IN PROGRESS.  
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Test branch:** `experiment/stage1-render-proof`  
**Workflow:** [Run 48760107511](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48760107511)  
**Test commit:** `4de3e6c702a5ee95312a98557b0e950c55deaab6`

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
