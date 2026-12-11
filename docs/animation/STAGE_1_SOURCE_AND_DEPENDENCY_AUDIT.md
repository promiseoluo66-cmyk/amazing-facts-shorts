# Stage 1 — Source, Dependency and Rendering Audit

**Audit date:** 2026-12-11  
**Status:** Source audit and short browser/MP4 proof completed; maintained-engine direct-source rerun and remaining quality/production gates are pending. **Stage 1 is not yet complete.**  
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Branch:** `docs/stickman-completion-roadmap`  
**Scope:** Inspect the three approved animation sources, their licences and dependencies, and establish the smallest credible rendering proof. No animation-engine implementation or main-branch change was made.

---

## 1. Executive result

**Source 3 — `cartoon-audio-short111 (1).zip` — remains the best candidate to test as the main animation foundation.** It already includes the character drawing library, cast presets, a 3D scene renderer, story timeline, audio synthesis/mixing and finishing utilities. Its architecture is 2D Canvas-drawn character cards placed in a Three.js 3D world. This is closer to the desired animated-cartoon look than a conventional still-image slideshow.

However, it is **not yet verified as a complete working renderer**. The archive does not include the Three.js npm package, Playwright package or Chromium browser. Its setup installs Three.js from npm and assumes Playwright is already available globally. It also has no npm lockfile or Python dependency manifest. The renderer cannot be called reproducible until those dependencies are pinned and a clean-runner render succeeds.

The character drawing layer was independently exercised and produced a 2400 × 2200 character-sheet PNG. It shows front and side drawings with different outfits, props and expressions. This was a Canvas 2D proof using the system's `skia-canvas` package—not a Playwright or Three.js render and not an MP4.

The included character code has **front and side** drawing functions. No dedicated three-quarter or back-view body drawing function was found. Those views remain future engineering work.

## 2. Exact input files and integrity

The source archives were loaded from the user's Library and extracted into a temporary audit directory only. The original archives were not modified.

| Input | Size | SHA-256 | ZIP integrity |
|---|---:|---|---|
| `cartoon-audio-short111 (1).zip` (Source 3) | 100,702 bytes | `88a5090076f9b2e3486776d996ef243727ee10d61ba827366cd8fc1a92fc40e7` | PASS — 26 files |
| `cartoon-short-kit.zip` (Source 2) | 444,936 bytes | `784c07e36df5e91ddf93c78a1dde6b98b3aa3e3c37cadff03c5603d3971ce788` | PASS — 14 files |
| standalone `SKILL.md` supplied with Source 2 | 14,934 bytes | `2ac0bf5f2ab7a689b3751050df664920d7763392a9287b0ce8d7254ea4cfc2ed` | Not a ZIP |

The Source 3 archive includes a second, newer `SKILL.md` inside its top-level folder. That embedded skill is the correct description for Source 3; the separately supplied `SKILL.md` describes the older Source 2 kit and must not be used as Source 3's setup instructions.

## 3. Source 3 inventory and findings

Archive: `cartoon-audio-short/kit/`

### Included files

- Web/character/scene code: `engine/web/main.js`, `story.js`, `terrain.js`, `castdefs.js`, `toonbase.js`, `cast.js`, `toon.js`, `motion.js`, `paint.js`, `index.html`, `charsheet.html`.
- Browser renderer: `engine/render.mjs`.
- Audio: `engine/audio/audio.py`, `dsp.py`, `finish_audio.py`, `instruments.py`, `mix.py`, `sfx_gen.py`.
- Tools: `engine/timing.py`, `sheet.py`, `engine/finish.sh`.
- Example: `example/script_mountain_man.txt`, `example/PLAN_mountain_man.md`.
- Setup/readme and `THIRD_PARTY_LICENSE_claude-animated-shorts.txt`.

### Architecture confirmed from code

- `main.js` creates a Three.js `WebGLRenderer` at 1080 × 1920 and exposes `window.renderFrame(f)` and `window.ready`.
- `story.js` declares `FPS = 30` and `TOTAL = 1254`, which is 41.8 seconds. This example duration is below the project's 59.5-second ceiling.
- Characters are drawn with Canvas 2D routines, converted to textures/cards, and placed in the Three.js scene. The overall output is therefore **2D character drawings in a 3D world**, not a pure 2D-only scene renderer.
- The view selector in `main.js` currently dispatches only to `bodyFrontX` and `bodySideX`.
- The setup script rebuilds `toon.js` by concatenating `toonbase.js` and `cast.js`. The supplied archive's existing `toon.js` matched that concatenation byte-for-byte in the audit copy.
- `render.mjs` imports `playwright`, starts a local HTTP server, waits for the page's ready flag and captures requested frames.
- `audio.py` creates music and SFX stems from a supplied voice track; `mix.py` combines voice, music and SFX into `mix.wav`; `finish.sh` then creates the final audio and muxes it with numbered JPEG frames using FFmpeg.
- The archive contains a story text and plan, but no finished MP4, rendered frame sequence or narration recording.

### Character-view finding

| View | Present in supplied character code? | Evidence |
|---|---|---|
| Front | Yes | `toonbase.js: bodyFront`; `cast.js: bodyFrontX` |
| Side | Yes | `toonbase.js: bodySide`; `cast.js: bodySideX` |
| Three-quarter | Not as a dedicated body view | No separate three-quarter body draw function was found; small `facing` offsets in front-face drawing are not a complete turn |
| Back | Not found | No dedicated back-view character body function found |

**Decision:** keep front and side as existing capabilities; schedule three-quarter and back as new view-system work. Do not fake them by rotating a front-facing bitmap.

### Setup and dependency findings

The bundled `tools/setup.sh`:
1. Copies the web engine, renderer, timing/contact-sheet tools and audio modules to a story project.
2. Creates a minimal web `package.json` containing only `type: module` and `private: true`.
3. Runs `npm i three@0.160.0` if Three.js is not already installed.
4. Concatenates `toonbase.js` and `cast.js` to produce `toon.js`.
5. Looks for a global Playwright package and symlinks it into the project if found. If it is not found, the script prints installation instructions rather than installing it itself.

Required runtime components:

| Dependency | In archive? | Audit environment | Reproducibility issue |
|---|---|---|---|
| Node.js | No | v22.16.0 | Meets documented Node 22.6+ minimum |
| npm | No | 10.9.2 | Package lock is missing |
| Three.js | No | Not installed/resolvable | Setup requests exact `three@0.160.0` from npm |
| Playwright | No | Not installed/resolvable | No version pin; setup assumes global installation |
| Chromium for Playwright | No | System Chromium 144.0.7559.96 exists | A system browser is not proof that Playwright's browser install works |
| Python | No | 3.13.5 | Version is not pinned by the archive |
| NumPy | No | Import available | No Python requirements/lock manifest |
| SciPy | No | Import available | Used by the audio synthesis modules; not declared in a requirements file |
| Pillow | No | Import available | Used by contact-sheet tooling; not declared in a requirements file |
| FFmpeg / ffprobe | No | 7.1.5 | Required by audio extraction, muxing and QA; version not pinned |

No `package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml`, `yarn.lock`, `requirements.txt`, `pyproject.toml`, or GitHub Actions workflow is included in Source 3.

The `npm view` metadata request for Three.js/Playwright did not return within the 20-second check window. No packages were installed during this audit. This does not prove that GitHub Actions or the user's own network cannot reach npm; it means installation has not been verified in this environment.

## 4. Source 2 inventory and findings

Archive: `cartoon-short-kit/`

Included files: `engine/index.html`, `main.js`, `motion.js`, `paint.js`, `roman.js`, `example/soldier/story.js`, `example/soldier/audio.py`, `example/soldier/stills.jpg`, `tools/setup.sh`, `render.mjs`, `timing.py`, `sheet.py`, `finish.sh`, and `README.md`.

Useful parts to retain as references:
- Scene and motion organisation in `main.js` and `motion.js`.
- Character-cast additions in `roman.js`, after compatibility review.
- Browser-frame capture workflow in `render.mjs`.
- Story timing and contact-sheet workflow in `timing.py` and `sheet.py`.
- Example story shot planning and the supplied contact sheet.

Do not reuse its setup script as our base:
- The archive does not include `toon.ts` or a `vendor/` directory. Setup clones the Source 1 repository to obtain `templates/bridge/toon.ts`.
- Setup obtains Three.js r160 through npm or a GitHub sparse clone.
- It strips TypeScript using Node's `module.stripTypeScriptTypes`.
- It assumes a global Playwright install and does not install or pin Playwright/Chromium.
- It has no npm lockfile or Python dependency manifest.

**Audio discrepancy:** Source 2's example `audio.py` applies an envelope-based music ducking operation, while the separately supplied skill guidance says not to use ducking and specifies a fixed gain plus limiter. Do not copy the example audio code without resolving that mismatch. Source 3's `mix.py` follows the no-ducking/fixed-gain approach described by its own embedded skill.

The Source 2 README says it is built on Source 1's MIT-licensed code, but the ZIP does not include a separate top-level licence for all of its own additions. Treat the upstream attribution as useful provenance, not proof that every file in Source 2 has the same licence.

## 5. Source 1 — GitHub reference repository

Repository: https://github.com/mromidev/claude-animated-shorts

Audit observations:
- The public repository declares an MIT licence and includes a root `LICENSE`.
- It includes `templates/bridge/toon.ts`, `cast.ts`, `world.ts`, `build.ts`, `paint.ts`, `lights.ts` and `story.ts`, plus reference frames and reports.
- `toon.ts` provides a Canvas 2D drawing API, facial expressions, blinking, `bodyFront` and `bodySide` drawing routines and walking mechanics.
- `cast.ts` builds character cards/crowds in a Three.js world and selects front/side drawing functions. The examined cast code does not provide a dedicated back-view or three-quarter body design.
- `world.ts`, `build.ts`, `paint.ts` and `lights.ts` are useful references for scene geometry, painted textures and lighting.
- `story.ts` is a detailed story-and-camera timeline example, including a crowd of 74 soldiers.
- This is a source/reference repository, not a ready-to-run standalone application for our pipeline. Its documented workflow uses Remotion and `@remotion/three`, Node, Python and FFmpeg. The repository's README describes 55–70-second examples; our Shorts cap remains stricter at 59.5 seconds.

Reuse rules:
- Only copy source files after checking the exact interfaces and preserving the MIT copyright/permission notice.
- Do not replace Source 3's custom `bodyFrontX`/`bodySideX` cast or renderer modules wholesale with upstream `bodyFront`/`bodySide` code; signatures and custom garment logic differ.
- Reference frames are identified by the README as style-study material. Do not treat them as reusable source assets.
- Check licences for any separate models, textures, props or downloaded assets before bundling them.

## 6. Licence and attribution status

| Source | Evidence | Current conclusion |
|---|---|---|
| Source 1 GitHub repository | Root MIT `LICENSE`; README says code/docs are MIT and reference frames are for style study | Code reuse is permitted under MIT if notice and conditions are preserved; check third-party assets separately |
| Source 2 ZIP | README attributes its upstream base to Source 1 MIT; no separate top-level licence found in the archive | Licence for all Source 2-specific additions is unclear; use as inspection/reference only until clarified |
| Source 3 ZIP | Contains `THIRD_PARTY_LICENSE_claude-animated-shorts.txt` with an MIT notice attributed to Mr omi; no general top-level `LICENSE` found | Upstream MIT attribution is present, but the licence scope for all custom kit files is not explicit; resolve before redistributing or publicly publishing adapted code |
| Three.js | Dependency is requested at `three@0.160.0`; package is not bundled | Preserve the dependency's own licence and notices when installed |
| Playwright/Chromium | Not bundled | Check package and browser licence/notices when selecting pinned versions |

No code from Source 1 or Source 2 has been copied into the repository as part of this Stage 1 audit. The ZIPs remain unmodified.

## 7. Tests and proof performed

### Passed checks

| Check | Result | What it proves |
|---|---|---|
| Source 3 ZIP integrity | PASS | All 26 ZIP members can be read |
| Source 2 ZIP integrity | PASS | All 14 ZIP members can be read |
| Node syntax | PASS — 9 JavaScript files | Files parse as JavaScript; this does not resolve/import missing packages |
| Python syntax | PASS — 8 Python files | Audio and utility modules compile; this does not prove all runtime paths work |
| Story timing arithmetic | PASS — 1254 frames ÷ 30 FPS = 41.8 s | Example timeline is under the 59.5-second duration target |
| Character-sheet drawing | PASS — PNG 2400 × 2200 | Canvas character drawing code executes and produces front/side character drawings |

Character-sheet proof created at audit time:
- Local file: `/mnt/data/stage1-source-audit/charsheet-proof.png`
- Size: 2400 × 2200 pixels; RGBA.
- It shows several front-view designs and side-view poses, including varied outfits, props and expressions.
- It was produced using `skia-canvas` with the included `toon.js` and `castdefs.js`, because the Playwright package is not installed. It is a drawing-layer proof only.

### Not passed / not yet proven

- Full page rendering through the supplied `render.mjs`: not run successfully because Playwright is not installed.
- Three.js import and WebGL scene initialisation: not proven because Three.js is not installed.
- Chromium WebGL/SwiftShader: direct system-Chromium attempts did not produce a screenshot; logs showed ANGLE/SwiftShader EGL initialisation failure. System browser presence alone is not enough.
- Full 30-FPS frame rendering: not tested.
- FFmpeg MP4 assembly with this engine: not tested because no rendered JPEG sequence and no example voiceover/audio stems are included in the archive.
- Render-speed, memory and GitHub Actions resource benchmark: not measured.
- A clean GitHub Actions run: not configured or executed.

## 8. Recommended smallest renderer proof

Do not start with the full 41.8-second example. First prove progressively:

1. **Character drawing page:** run `charsheet.html` using Playwright and capture its contact sheet from the browser.
2. **Single 3D frame:** install pinned Three.js and Playwright/Chromium in a clean Linux runner, load `index.html`, wait for `window.ready`, and render frame 0 using `window.renderFrame(0)`.
3. **Short motion sample:** render a small set of frames (for example 0–30) and create a 1-second preview, confirming that pose and scene state change rather than showing a static image.
4. **Tiny MP4 proof:** create an MP4 from that small frame sequence with generated/test audio, then verify dimensions, frame rate, duration and audio stream with ffprobe.
5. Only after these succeed, measure performance and decide whether the 41.8-second story and three-videos-per-day target fit free GitHub Actions limits.

For reproducibility, pin Node, `three@0.160.0`, Playwright and its browser version, Python packages (NumPy, SciPy, Pillow), and the FFmpeg runner image/build. Commit a package lock and Python requirements/constraints file as part of a later approved implementation task. Do not add or trigger a workflow until the dependency and licence decisions are settled.

## 9. Stage 1 exit checklist

- [x] Locate the exact Source 2 and Source 3 user uploads.
- [x] Verify ZIP integrity and record SHA-256 hashes.
- [x] Inventory the files in both ZIPs.
- [x] Inspect setup scripts, entry points, imports, audio flow and story timing.
- [x] Compare the standalone Source 2 skill file with Source 3's embedded skill file.
- [x] Identify current front/side character view support and missing three-quarter/back views.
- [x] Check Source 1 repository licence and major reusable modules.
- [x] Run JavaScript and Python syntax checks.
- [x] Produce and inspect a Canvas 2D character-sheet proof.
- [ ] Verify Three.js/Playwright/Chromium installation with pinned dependencies.
- [ ] Render a browser character sheet through Playwright.
- [ ] Render and inspect a real Three.js frame and short animated preview.
- [ ] Assemble and inspect a short MP4.
- [ ] Measure clean-runner render time and resource use.

**Stage 1 status: IN PROGRESS.** The source and dependency audit is documented, but the full renderer proof is still a required gate. Do not mark Stage 1 complete until the remaining unchecked rendering and clean-runner checks pass.


## 10. Free cloud-runner feasibility

The Amazing Facts Shorts repository is currently **public** (verified from its GitHub repository metadata). GitHub's current documentation says standard GitHub-hosted runners are free and unlimited for public repositories. The documented `ubuntu-latest` standard runner has 4 CPUs and 16 GB RAM; do not choose a larger paid runner.

Official references:
- https://docs.github.com/en/actions/concepts/billing-and-usage
- https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job

This provides a viable $0 place to run the eventual render proof. No Actions workflow was added or triggered during this audit. The source ZIP has not been copied into the public repository because the licence scope for its custom files is not explicit. Before a workflow can test this exact archive on that runner, either clarify permission to place the kit's code in the public repository, or provide a suitable private/temporary test location with a confirmed no-charge runner configuration. Do not upload the archive or its custom code publicly without resolving that decision.


## 11. Follow-up test run and permission clarification — 2026-12-11

The user has now confirmed that the person who supplied Source 3 is its author and gave permission to use and adapt it. This resolves the earlier permission question for this project's use and adaptation. It does not change the need to preserve third-party notices or verify licences for separately bundled dependencies/assets. The user has authorised testing on the isolated roadmap branch; the main branch remains untouched.

### Additional character-specific drawing test

- Test character: `MANJHI_Y` from `castdefs.js`.
- Executed the supplied `bodyFrontX` and `bodySideX` drawing functions directly with the included `toon.js` and `castdefs.js`.
- Result: PASS — generated a 1200 × 900 PNG showing the same character in front and side poses, including his turban, beard, cream clothing and hammer prop.
- Output: `MANJHI_Y-front-side-test.png`.
- SHA-256: `3d347bdca6ba9106ecda43ebe1841f0b2f29369697fed14a528dd137ad16a6df`.
- This remains a Canvas 2D drawing-layer test. It is not a browser/Three.js animation render.

### Additional syntax and dependency-install attempt

- JavaScript syntax check: PASS for the renderer and all 9 web JavaScript files.
- Python compile check: PASS for all 8 Python files.
- Attempted to install pinned Playwright `1.65.2` in a clean local test copy using npm. The command exceeded the 120-second execution limit; Playwright and Three.js were not installed. No package install or browser render is claimed as successful.
- Therefore, browser capture, WebGL scene initialisation, animated frame rendering and MP4 assembly remain unverified. A clean GitHub Actions runner is still the next viable place to test dependencies, but the exact Source 3 archive must first be made available to that runner. No workflow was created or triggered in this follow-up.

**Current decision:** continue with Source 3 and MANJHI_Y for the first renderer test. Permission is no longer the blocker. The remaining blocker is transferring the exact source archive into the isolated test branch/runner without corrupting it, then installing and verifying the pinned dependencies. Stage 1 remains IN PROGRESS.


## 12. Clean GitHub Actions browser render follow-up — 2026-12-11

The earlier statements in Sections 7–9 that browser rendering, animated frame rendering and MP4 assembly were unverified are superseded by the two browser-proof addenda and the successful workflow runs. A clean GitHub-hosted runner installed pinned Playwright 1.65.2, Three.js 0.160.0 and Chromium, rendered the character sheet, rendered 30 frames, assembled a 1080 × 1920 / 30 FPS / 1-second H.264 MP4, and uploaded the evidence artifact.

The latest four-view fixture run is [GitHub Actions run 48782636596](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48782636596). It passed the fixture regression tests, archive checksum, syntax checks, Chromium character sheet, four-view turnaround, 30-frame render, MP4 assembly and artifact upload.

**Four-view scope:** the new front/three-quarter/side/back functions are injected into the extracted Source 3 copy by a CI test script. The original source ZIP remains unchanged. The rendered sheet proves the test fixture runs; it does not establish a production-integrated four-view system. The three-quarter view is currently a horizontally compressed front drawing, and the back view is a rear-head overlay. Both need quality refinement and view-transition tests.

**Updated status:** browser/Three.js rendering and short MP4 assembly are now verified in the isolated GitHub Actions environment. Full-length performance, continuous movement, audio, permanent source packaging, complete licence/dependency review and production acceptance remain open. Stage 1 remains IN PROGRESS. The main branch remains untouched.


## 13. Maintained four-view source update — 2026-12-11

The earlier Section 12 statement that the four-view code existed only as a CI-injected test-copy modification is now superseded.

The isolated branch now contains a maintained Source 3 engine at `animation_engine/source3/engine/`. The implementation is committed in:
- `web/cast.js`: `bodyThreeQuarterX` and `bodyBackX`.
- `web/main.js`: four-view dispatch for front, three-quarter, side and back.
- `web/toon.js`: generated combined drawing module used by the engine.

The original ZIP remains unchanged and checksum-verified. The workflow has a one-time bootstrap path for creating the maintained copy when it is absent; it then renders the character sheet, turnaround and 30-frame sequence from the maintained directory. The bootstrap/render run succeeded: [48784258994](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48784258994).

The first vendor commit accidentally included Python `__pycache__` bytecode created by the syntax check. Those generated files were removed in follow-up commits; only source files should remain in the maintained engine. The syntax-check implementation should avoid committing generated bytecode on future bootstrap runs.

**Still required:** run the workflow again after the maintained source is committed, verify it takes the direct-source path without extracting/patching the archive, and inspect the resulting images. The three-quarter and back drawing algorithms also need visual refinement and view-transition tests. Stage 1 remains IN PROGRESS. No merge or main-branch change has been made.
