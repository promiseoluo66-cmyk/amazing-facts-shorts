# Stickman Explainer Engine — Draft Architecture

Status (updated 10 December 2026): Stickman Engine V2 retains strict scene planning, deterministic Pillow/FFmpeg rendering, offline media quality checks, and the existing script/audio handoff. On `docs/stickman-completion-roadmap`, Stage 4.8 now loads and verifies the 14 approved clothed mascot sprites, assembles them with source-art pivots, and renders deterministic walk/run/wave preview motion. The current rig is a pivot-based sprite assembly; the full hierarchical skeletal/IK and keyframe system remains future Stage 5–6 work. The scheduled workflow currently creates topics and scripts three times daily; full automatic video production is still gated and is not yet proven to complete three videos per day. See the completion roadmap and current-state audit below.

## 1. Purpose

Use Stickman Engine V2 as the production video renderer. The old stock-footage/Pixabay path is retained as legacy code but paused; the active production workflow does not call it.

Stickman Engine V2 shares the existing topic queue, source research, approved script, fact-check gate, and Piper narration. It turns visual scene instructions into clean 2D stickman explainer scenes rather than searching for stock clips.

Initial output target:
- 1080 × 1920 vertical video
- 30 frames per second
- H.264 MP4 with the existing narration audio
- Existing Shorts duration window: 15–59.5 seconds

The first version does not add landscape output.

## 2. Existing pipeline findings

The current repository provides these reusable stages:

1. `scripts/pick_topic.py` selects a topic from `data/topics.json`, researches it through Tavily, and passes source material to the Script generator workflow.
2. `.github/workflows/script-generator.yml` runs `scripts/generate_script.py`, which writes `output/script.json` and `output/facts.txt`.
3. `scripts/factcheck.py` and `scripts/factcheck_gate.py` check the supplied sources and require scene text to match the narration exactly.
4. `scripts/voice.py` creates `output/voice/narration.mp3` and `output/voice/words.json`. The word file contains approximate word start/end timings and separately flags the spoken CTA.
5. The production workflow runs `scripts/stickman/scene_generate.py` after fact-checking and narration, then `scripts/stickman/pipeline.py` to validate the scene plan, render the MP4, and run the quality gate. The old `scripts/make_gate.sh` / `scripts/footage.py` path is not invoked.
6. `scripts/approval_prepare.py` expects the final MP4, script JSON, and a passing quality JSON. The separate Telegram approval workflow checks out `main` and uploads privately only after owner approval.

Important integration constraint: `scripts/render.py` is a top-level executable script, not a safe importable renderer. It expects stock-footage files. Engine 2 must have its own renderer and quality checker and must not call the stock footage gate.

## 3. Production routing

The active production workflow is fixed to Stickman Engine V2 (json_animation). It calls the existing Wekoya scene planner and then the deterministic Pillow/FFmpeg renderer. The legacy stock-footage/Pixabay path remains in the repository only for reference and rollback; it is not an automatic fallback.

A missing or invalid scene plan, model failure, renderer failure, or quality-gate failure stops the video job. The workflow must never silently switch to stock footage. The data/engine_routing.json file records this selected engine, while .github/workflows/make-video.yml is the executable production route.

## 4. Engine 2 data flow

Engine 2 receives:
- `output/script.json`: approved title, narration, scenes and factual/script metadata.
- `output/voice/narration.mp3`: final Piper narration.
- `output/voice/words.json`: timing reference for scene placement and captions.
- A separate visual-scene JSON document generated from the approved script.

The visual-scene document may describe only permitted visual elements: stickman characters and poses, facial expressions, simple props, shapes, labels, diagrams, arrows, backgrounds and scene transitions.

It must not rewrite, summarise, extend or replace approved narration or factual claims. The script and Piper timing files remain authoritative. Scene JSON must be validated against a strict schema; no arbitrary Python, shell, HTML or executable instructions may be accepted.

The renderer should use Python with Pillow drawing primitives and supersampling for smooth vector-like graphics. FFmpeg will assemble the timed frames/scenes, attach the existing narration, and encode the MP4. Avoid adding a large graphics stack unless a tested requirement justifies it.

## 5. Wekoya Bridge model evaluation

The repository's current DeepSeek and Stickman model calls use the OpenAI-compatible Wekoya Bridge endpoint:

`https://wekoya-api.wekoya.tech/v1/chat/completions`

Use the `WEKOYA_API_KEY` GitHub Actions secret. Never print, store in artifacts, or commit the key.

The production scene planner uses `deepseek-v4.1-flash` through Wekoya Router. The live comparison has already selected this model; the production planner makes one request with no retries.


Diagnostics record model acceptance, HTTP outcome, latency, response validity and token-usage metadata when supplied. Credentials and raw provider response bodies are not saved. Do not reintroduce Groq or Gonka.

## 6. Output contract

Engine 2 must write the same handoff files as Engine 1:

- `output/video/final.mp4`
- `output/script.json` (the existing approved script, unchanged)
- `output/quality.json` with `verdict: "pass"` only after every required technical check succeeds.

The quality report should include technical duration, dimensions, frame rate, codecs, audio presence, and clear reasons for any failure. Missing files, invalid scene JSON, render errors, invalid media, blank frames, audio problems, or duration mismatch must fail closed.

Engine 2 must not mark a video as passing merely because rendering completed. Automated checks cover technical correctness; the owner still reviews the actual video before any upload.

## 7. Workflow and safety boundaries

- New Engine 2 workflows are manual-dispatch only during development.
- Model comparison is manual-dispatch only and must not create a production video.
- Engine 2 must not send Telegram delivery messages or trigger YouTube uploads during branch testing.
- Use a shared video-production concurrency group for workflows that write to the common `output/` paths.
- Do not invoke the paused Pixabay footage workflow or silently fall back to stock footage.
- Do not reintroduce Groq or Gonka.
- Draft branch tests must stop before the live approval workflow. The current approval workflow checks out `main`; reuse the existing private-upload approval path only after the new engine is reviewed and merged into `main`.
- No merge, production dispatch, public-repository change, billing activation, message sending or publishing is authorised by this design document.

## 8. Implemented Engine 2 files

- `scripts/stickman/schema.py` and `scene.schema.json`: strict visual scene contract.
- `scripts/stickman/validate.py`: fail-closed scene-plan validation and SHA-256 binding to the approved script.
- `scripts/stickman/scene_generate.py`: compact AI visual-decision generation; live calls remain separately approved.
- `scripts/stickman/model_test.py` and `scene_benchmark.py`: manual-only model diagnostics.
- `scripts/stickman/render.py`: deterministic Pillow graphics, scene timing, FFmpeg camera effects and H.264 encoding.
- `scripts/stickman/qc.py`: fail-closed media inspection and quality report.
- `scripts/stickman/pipeline.py`: validation → render → quality orchestration.
- `tests/test_stickman_*.py`: schema, validation, generation, rendering, media QC and pipeline regression tests.

The current renderer keeps its graphics primitives in `render.py`; separate character/prop/template modules are not required for this first working version. Engine 1's `scripts/render.py` remains untouched.

## 9. Implementation progress

- Task 2.1: strict visual scene JSON Schema and schema tests implemented.
- Task 2.2: fail-closed runtime validation, approved-script hash binding and order checks implemented.
- Task 2.3: secure one-shot Wekoya client implemented for the two allow-listed candidates (DeepSeek and Inkling). It uses `WEKOYA_API_KEY` through environment injection, never retries, limits response size, and emits only safe diagnostics. Offline tests run without credentials or network access.
- Task 2.4: manual live comparison is not yet run. It requires a separately approved dispatch because it makes two external API requests. No candidate is selected until those measured results exist.


## 10. Scene Generation V2

The original full-scene model output was too verbose and frequently truncated or failed schema validation. V2 changes the boundary: the AI returns compact, enum-only creative decisions for each approved scene. It still chooses the visual composition, background, camera, movement, actor pose/expression and visual props. Python supplies exact positions, scales, facing and connector endpoints.

The V2 generator sends each approved scene's text and visual hint rather than duplicating the full narration, and it does not ask the model to reproduce the production schema or source hash. Python attaches the SHA-256 of the exact approved script file, expands the decisions, and runs the unchanged production validator before writing the scene plan.

Safety limits: one request, no retries, 1,200 maximum completion tokens, 60-second socket-operation timeout, 64 KiB response cap, 16 KiB compact prompt cap, 500-character per-scene narration limit and 350-character visual-hint limit. Safe diagnostics record whether a failure occurs before response headers, while reading the body, or while parsing the response. A timeout before headers does not identify whether the Wekoya Bridge or upstream model is responsible. Offline tests mock the HTTP response and never call the AI provider. A live model test remains separately gated by explicit owner approval.

Engine implementation was integrated into `main`; the production workflow cutover is maintained in `integrate/stickman-production-default` until merged.


Latest offline verification: **105 tests passed**, including the real FFmpeg MP4 render → quality-gate integration test; `python -m compileall -q scripts/stickman` passed. See [GitHub Actions run #46724611366](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/46724611366). The model API was not called; live testing remains separately gated.


## 11. Stage 3 — graphics and rendering

Implemented on `scene-generation-v2`:

- Pillow renders 2D stickman characters, props, connectors, preset backgrounds and caption panels at 2× supersampling before resizing to the fixed vertical frame.
- Scene text comes only from the approved script. The renderer does not let the model supply captions or modify narration.
- Piper word timings determine scene intervals. Inter-scene pauses are preserved, the opening scene begins at video time zero, and the final scene ends with the audio.
- FFmpeg applies allow-listed camera movement and motion treatments, joins scene segments, and muxes the existing narration.
- The output profile is fixed to 1080×1920 at 30 fps, H.264 video and AAC audio.

## 12. Stage 4 — QA and integration

Implemented on `scene-generation-v2`:

- `pipeline.py` validates the script-bound scene plan, renders the MP4 and runs the quality gate in sequence.
- `qc.py` checks duration, dimensions, frame rate, H.264/AAC streams and black-frame segments. Missing media/tools or failed checks produce a fail verdict.
- The integration test generates temporary approved script/scene/audio fixtures, renders a real MP4 with FFmpeg, then verifies it through the quality gate.
- The dedicated offline workflow runs the full suite and Python compile check. The Make video push-validation job also runs the repository tests; its actual video job is skipped for push events.
- Offline checks do not call the AI provider, deliver to Telegram, or publish to YouTube. The production workflow calls Wekoya only when the owner explicitly continues from script generation into video production.

A passing technical report is not a substitute for owner review of the rendered video.


---

# 13. Completion roadmap — three animated Stickman Shorts per day

**Target:** Produce three original, fact-checked, narrated and genuinely animated vertical Shorts every day. Each final video must be 1080 × 1920, 30 FPS, H.264 MP4, and shorter than 59.5 seconds. The character must be clothed and assembled from reusable image sprites attached to a hierarchical rig. The result must be continuous animation, not a slideshow.

**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Production foundation:** existing `scripts/stickman/` Engine V2 package.  
**Do not create a parallel Stickman engine.** Add focused submodules under the existing package only when the audit proves they are needed. Keep the legacy top-level `scripts/render.py` separate and do not import it into Engine V2.

## 13.1 Stage 1 — Baseline audit and safe integration plan

- [ ] 1.1 Record the exact base commit and branch before implementation.
- [x] 1.2 Map all existing Stickman source files, schemas, tests, workflows and output contracts. Evidence: [Stage 1.2 inventory](stickman-stage-1.2-inventory.md); dedicated package boundary: [stickman_pipeline/README.md](../stickman_pipeline/README.md).
- [x] 1.3 Identify reusable Engine V2 components and implement the thin adapter. Evidence: [Stage 1.3 reuse assessment](stickman-stage-1.3-reuse-assessment.md); adapter and offline tests in stickman_pipeline/engine_v2.py and tests/test_stickman_pipeline_adapter.py. GitHub Actions run #446 is the required verification gate.
- [x] 1.4 Audit all existing branches and open Stickman pull requests; classify reusable, merged and obsolete work. Evidence: docs/stickman-stage-1.4-branch-audit.md.
- [x] 1.5 Reconcile this architecture with the executable workflows, package ownership and dependency-ordered implementation plan. Evidence: docs/stickman-stage-1.5-architecture-plan.md; dependency plan/tests in stickman_pipeline/implementation_plan.json and tests/test_stickman_implementation_plan.py. GitHub Actions run #449 passed all 160 tests. Evidence: [Stage 1.5 architecture plan](stickman-stage-1.5-architecture-plan.md) and `stickman_pipeline/implementation_plan.json`.
- [x] 1.6 Confirm that Graphify remains untouched and is not duplicated. Evidence: [Stage 1.6 Graphify preservation audit](stickman-stage-1.6-graphify-audit.md); workflow blob SHA matches `main` (`acffa33e9d432275b5b638f1d8c41392cc194aba`), with one Graphify workflow and no duplicate Graphify paths.
- [ ] 1.7 Run the offline ledger contract tests and record CI evidence. Ledger artifacts are committed; full Stage 1.7 completion remains gated on the test suite passing.

**Exit criteria:** A verified file-by-file reuse/change/add plan exists. No existing production feature has been removed or overwritten. Stage 1.4 branch and PR inventory is complete; no unapproved merges or destructive changes were made. Stage 1.3 implementation and offline Actions verification are complete. Run #446 passed. Stage 1.5 architecture/workflow reconciliation and dependency plan are committed; offline CI result is the final verification gate.

## 13.2 Stage 2 — Script, research and fact-check engine

Reuse the existing topic queue, source research, script generator and fact-check gate.

- [ ] 2.1 Keep Wekoya Bridge as the OpenAI-compatible DeepSeek connection.
- [ ] 2.2 Reuse `WEKOYA_API_KEY` through GitHub Secrets/environment variables only.
- [ ] 2.3 Keep the approved DeepSeek model configurable and explicitly allow-listed.
- [ ] 2.4 Generate scripts with title, hook, narration, scene text, visual hints and factual claims.
- [ ] 2.5 Preserve source URLs and evidence for every factual claim.
- [ ] 2.6 Require scene text to match the approved narration exactly.
- [ ] 2.7 Validate the script JSON before any downstream stage.
- [ ] 2.8 Prevent duplicate topics and scripts.
- [ ] 2.9 Repair the topic-queue exhaustion condition so the schedule does not stop when no topics are marked Ready.
- [ ] 2.10 Keep model calls bounded, diagnostics safe and failures closed.

**Exit criteria:** Each production job receives one approved, fact-checked and schema-valid script. No visual model may rewrite facts or narration.

## 13.3 Stage 3 — Visual scene planning with Wekoya DeepSeek

Reuse `scripts/stickman/scene_generate.py`, `schema.py`, `scene.schema.json` and `validate.py`.

- [ ] 3.1 Preserve the compact enum-based model response instead of asking the model to generate arbitrary code or free-form renderer instructions.
- [ ] 3.2 Extend the scene contract to describe character actions, facing, expressions, props, environment, depth/layer order and interaction targets.
- [ ] 3.3 Add explicit actions needed by the story, such as walking, waving, pointing, holding, sitting, standing and object interaction.
- [ ] 3.4 Keep exact geometry, rig transforms and rendering decisions under Python control.
- [ ] 3.5 Bind every scene plan to the exact approved script using the existing SHA-256 validation.
- [ ] 3.6 Add schema and regression tests for every new field and action.
- [ ] 3.7 Keep live Wekoya comparisons and model requests behind explicit approval.

**Exit criteria:** A validated scene plan describes what the character and environment should do without being allowed to execute arbitrary instructions.

## 13.4 Stage 4 — Pollinations image and sprite asset engine

Pollinations is the approved candidate for generated visual assets. The Seed-tier key and free-volume assumptions must be verified against the account's actual limits before production use.

- [x] 4.1 Verify the current Pollinations endpoint, authentication method, Seed-tier/free-quota assumptions and usage terms. Evidence: [Stage 4.1 Pollinations provider verification](stickman-stage-4.1-pollinations-verification.md); public contract verified 2026-12-09. No universal Seed-tier quota documented; account balance and model price must be owner-checked before live generation.
- [ ] 4.2 Store the Pollinations credential in a GitHub Secret; never commit or log it.
- [ ] 4.3 Build a separate asset-generation client with timeouts and bounded retries.
- [ ] 4.4 Apply the requested five-second delay between image requests.
- [ ] 4.5 Handle HTTP 429 using bounded backoff and provider retry guidance.
- [x] 4.6 Generate a consistent master character design. Evidence: [Stage 4.6 approved master-stickman reference](stickman-stage-4.6-master-character.md); owner-approved image stored at `assets/stickman/characters/fact-shock-mascot-v1/reference.webp`; prompt, asset integrity and full offline regression tests passed (Make Video Run #574 and Stickman Run #157).
- [x] 4.7 Generate separate transparent sprites for head, torso, upper/lower arms, hands, upper/lower legs and feet as required by the rig. Evidence: [Stage 4.7 sprite asset report](stickman-stage-4.7-sprite-assets.md); 14 RGBA PNGs and manifest verified, ZIP integrity/checksums passed, Stage 4.7 workflow Run #48528472455 and repository validation Run #48528472550 passed.
- [x] 4.8 Attach the approved clothing/accessory details to their corresponding body parts and integrate the 14-part sprite set into the existing renderer with basic 30-fps walk/run/wave preview motion. The Stage 4.7 art already contains the cap, hoodie, gloves and sneakers, so those approved assets were reused instead of generating duplicates. Evidence: [Stage 4.8 sprite integration report](stickman-stage-4.8-sprite-integration.md); Make Video validation Run #48536985282 passed 295 tests and compileall; Stickman unit-test Run #48536985571 passed 295 tests and compileall. Real MP4 proof: 1080×1920, 30 fps, 450 frames, 15 seconds, H.264/AAC.
- [ ] 4.9 Generate reusable backgrounds, props and environment assets.
- [ ] 4.10 Validate dimensions, alpha transparency, image format and file integrity.
- [ ] 4.11 Store asset metadata, prompt/version information and character identity references.
- [ ] 4.12 Reuse existing assets where possible instead of regenerating them for every scene.

**Exit criteria:** A consistent, validated sprite and environment library is available to the animation engine. No image-generation call is made during offline tests.

## 13.5 Stage 5 — Skeletal rig and clothed character construction

The required capability is hierarchical skeletal animation. PySpine is a candidate, not a mandatory dependency.

- [ ] 5.1 Inspect the current `SaxonRah/PySpine` implementation, including its newer rewrite, dependencies and licence.
- [ ] 5.2 Verify compatibility with the repository's selected Python and Pygame versions.
- [ ] 5.3 Run its own offline examples/tests in an isolated experiment before integration.
- [ ] 5.4 Confirm that its sprite attachment-point hierarchy can support our character and clothing requirements.
- [ ] 5.5 If unsuitable, implement a lightweight custom rig using Pygame transforms and rotation math.
- [ ] 5.6 Define a root/torso hierarchy with neck, head, shoulders, elbows, wrists, hips, knees and ankles.
- [ ] 5.7 Attach sprites to named pivots and parent bones.
- [ ] 5.8 Attach shirts, trousers, shoes, hats and accessories to the correct body parts.
- [ ] 5.9 Preserve draw order and attachment transforms as parents move.
- [ ] 5.10 Add rig validation, JSON serialization and deterministic reload tests.

**Exit criteria:** One character rig can be loaded and posed. Every attached body and clothing part follows the correct parent transform without visible separation.

## 13.6 Stage 6 — Character animation and motion engine

- [ ] 6.1 Implement keyframe sampling and interpolation.
- [ ] 6.2 Implement reusable walk and run cycles.
- [ ] 6.3 Implement waving, pointing, explaining and thinking gestures.
- [ ] 6.4 Implement sitting, standing, jumping and celebration.
- [ ] 6.5 Add inverse kinematics if needed for hand/foot targets.
- [ ] 6.6 Prevent foot sliding and preserve ground contact.
- [ ] 6.7 Support transitions and blending between actions.
- [ ] 6.8 Make clothing and accessories follow body movement.
- [ ] 6.9 Drive action timing from the validated scene plan and narration timing.
- [ ] 6.10 Render continuous frames at exactly 30 FPS.
- [ ] 6.11 Add deterministic motion tests and visual regression fixtures.

**Exit criteria:** The character performs continuous, understandable movement at 30 FPS. A static pose sequence or slideshow does not pass.

## 13.7 Stage 7 — Animated environments and object interaction

- [ ] 7.1 Add a scene graph for characters, props and environment layers.
- [ ] 7.2 Support background, middle-ground and foreground ordering.
- [ ] 7.3 Implement camera movement and scene transitions.
- [ ] 7.4 Add depth-aware placement so the character can pass behind or in front of objects.
- [ ] 7.5 Add lighting and grounded shadows where supported by the renderer.
- [ ] 7.6 Implement object attachment and holding.
- [ ] 7.7 Implement defined interactions such as opening a door, picking up an object or pointing at a diagram.
- [ ] 7.8 Validate contact points and interaction timing.
- [ ] 7.9 Keep all scene elements within the safe vertical frame.

**Exit criteria:** The character can move through a composed environment and perform tested interactions with props.

## 13.8 Stage 8 — Narration, subtitles and sound

Current repository audio uses Piper and produces narration plus word timings. Edge-TTS is the requested target to evaluate; do not remove Piper until the replacement passes equivalent tests.

- [ ] 8.1 Evaluate Edge-TTS reliability, voice quality, output format and free-use constraints.
- [ ] 8.2 Implement Edge-TTS narration generation if it meets the project requirements.
- [ ] 8.3 Preserve Piper as a tested fallback until migration is verified.
- [ ] 8.4 Generate valid SRT subtitles and accurate timing data.
- [ ] 8.5 Synchronize scene actions with narration.
- [ ] 8.6 Add sound effects for meaningful character/environment actions.
- [ ] 8.7 Balance narration, effects and optional background music.
- [ ] 8.8 Test audio duration, missing segments and synchronization.

**Exit criteria:** Narration, subtitles, animation and sound effects are synchronized. A failed voice service cannot produce a falsely passing video.

## 13.9 Stage 9 — Frame rendering and MP4 assembly

Reuse the existing output contract and FFmpeg quality-tested path. The renderer may be extended or replaced only after a real comparison proves the new path works.

- [ ] 9.1 Render animation frames from the skeletal runtime.
- [ ] 9.2 Verify exact 1080 × 1920 dimensions and 30 FPS.
- [ ] 9.3 Assemble frames and audio with FFmpeg; use MoviePy only if a tested need justifies the dependency.
- [ ] 9.4 Add subtitles using the approved subtitle timing.
- [ ] 9.5 Encode H.264 MP4 with AAC audio.
- [ ] 9.6 Enforce the under-59.5-second Shorts limit.
- [ ] 9.7 Write through temporary files and replace final outputs only after successful encoding.
- [ ] 9.8 Preserve the established output paths used by approval and upload workflows.

**Exit criteria:** A real playable MP4 is created from moving rigged frames, narration and subtitles.

## 13.10 Stage 10 — Quality control and visual verification

Reuse `scripts/stickman/qc.py` and its existing offline integration tests, extending them for the new renderer.

- [ ] 10.1 Check file existence, codec, dimensions, FPS and duration.
- [ ] 10.2 Check audio stream and synchronization.
- [ ] 10.3 Detect black frames, blank scenes and render corruption.
- [ ] 10.4 Verify that the character is visible and within frame bounds.
- [ ] 10.5 Verify that the character actually changes pose/moves across frames.
- [ ] 10.6 Check sprite attachment and clothing alignment using deterministic fixtures.
- [ ] 10.7 Check scene transitions and object interactions.
- [ ] 10.8 Check narration/subtitle agreement and fact-check status.
- [ ] 10.9 Produce a detailed `output/quality.json` report.
- [ ] 10.10 Fail closed if any required check is missing or fails.
- [ ] 10.11 Require owner visual review before any upload.

**Exit criteria:** Technical tests and a real rendered-video inspection both pass. Rendering completion alone is not a quality pass.

## 13.11 Stage 11 — Orchestrator and reliable daily production

- [ ] 11.1 Connect the existing script, fact-check, scene, asset, rig, animation, audio, render and QC stages.
- [ ] 11.2 Keep the orchestration idempotent so reruns do not duplicate a video.
- [ ] 11.3 Track each video's job ID and stage status.
- [ ] 11.4 Add bounded retries only for safe transient failures.
- [ ] 11.5 Save useful diagnostics without credentials or raw secret data.
- [ ] 11.6 Resume from safe checkpoints where possible.
- [ ] 11.7 Clean temporary files without deleting approved outputs.
- [ ] 11.8 Preserve the existing Telegram notification and approval handoff.

**Exit criteria:** One orchestrated job can produce one complete quality-approved video from an approved topic.

## 13.12 Stage 12 — GitHub Actions scheduling and three-video capacity

- [ ] 12.1 Preserve the existing three daily Nigeria-time schedule slots unless the owner changes them.
- [ ] 12.2 Connect scheduled topic/script jobs to complete video production only after the full pipeline is verified.
- [ ] 12.3 Ensure three jobs use unique job IDs and do not overwrite shared outputs.
- [ ] 12.4 Use safe concurrency and isolated per-job working directories.
- [ ] 12.5 Verify GitHub Actions runtime, artifact retention and storage limits.
- [ ] 12.6 Verify Wekoya and Pollinations account limits before enabling daily production.
- [ ] 12.7 Test one complete job first, then a controlled multi-job run.
- [ ] 12.8 Monitor failures and prevent repeated API calls or duplicate uploads.

**Exit criteria:** Three complete videos can be produced each day within verified free/approved service limits. Three script-generation runs alone do not satisfy this stage.

## 13.13 Stage 13 — YouTube delivery, approval and launch

- [ ] 13.1 Reuse the existing Telegram approval and private-upload safeguards.
- [ ] 13.2 Generate and validate title, description, tags and thumbnail.
- [ ] 13.3 Deliver the completed video for owner review.
- [ ] 13.4 Verify the approval record before upload.
- [ ] 13.5 Upload privately only after the existing approval process authorizes it.
- [ ] 13.6 Verify the uploaded video's metadata and processing status.
- [ ] 13.7 Keep public publishing disabled until separately authorized and eligible.
- [ ] 13.8 Run a monitored production trial before enabling the full daily schedule.

**Exit criteria:** The system safely generates, reviews and delivers three videos per day. Public publishing remains subject to explicit owner approval.

---

# 14. Current-state audit — 8 December 2026

This section records what was observed on `main` during the read-only audit. It is not a claim that all production stages are complete.

## 14.1 Confirmed reusable components

| Existing component | Current role | Roadmap decision |
|---|---|---|
| `scripts/pick_topic.py` and topic data | Topic selection/research | Reuse; fix queue exhaustion |
| `scripts/generate_script.py` | Wekoya DeepSeek script generation | Reuse and harden |
| `scripts/factcheck.py` / `factcheck_gate.py` | Fact validation | Preserve |
| `scripts/voice.py` | Piper narration and word timing | Preserve while evaluating Edge-TTS |
| `scripts/stickman/scene_generate.py` | Wekoya visual scene decisions | Extend schema and action vocabulary |
| `scripts/stickman/schema.py`, `validate.py` | Strict scene contract and script binding | Preserve and extend with tests |
| `scripts/stickman/render.py` | Pillow drawing and FFmpeg rendering | Reuse selectively; upgrade character runtime |
| `scripts/stickman/pipeline.py` | Validate → render → QC orchestration | Extend; avoid duplicate orchestrator |
| `scripts/stickman/qc.py` | Fail-closed media checks | Extend for motion and rig checks |
| `scripts/approval_prepare.py` and Telegram approval | Owner review/private upload handoff | Preserve |

## 14.2 Confirmed gaps against the new target

- Current `scripts/stickman/render.py` imports Pillow and uses FFmpeg; it does not import Pygame.
- Current character drawing is procedural 2D line art, not a reusable clothed sprite rig.
- `requirements-stickman.txt` currently lists JSON Schema and Pillow; it does not install PySpine, Pygame, MoviePy or Edge-TTS.
- No Pollinations asset-generation client or sprite-part library was found in the audited Engine V2 package.
- No verified skeletal hierarchy, clothing attachments, inverse kinematics or prop-contact system is present in the current renderer.
- Existing media tests prove deterministic MP4 rendering and technical QC for the current renderer; they do not prove the new skeletal-animation requirements.

## 14.3 Current automation boundary

- `.github/workflows/daily.yml` schedules topic/script runs at 08:00, 14:00 and 19:00 UTC (09:00, 15:00 and 20:00 Nigeria time).
- The daily workflow comment and configuration state that video generation is separately gated.
- `.github/workflows/script-generator.yml` defaults `continue_to_video` to `false`.
- Its explicit continuation starts `make-video.yml` only when the input is `true`.
- The Make video workflow's production video job is manual-dispatch-only in the current main workflow configuration.
- Therefore, the existing three daily scheduled runs do not yet prove three complete videos per day.
- The existing Telegram review/private-upload flow is a safety boundary and must not be bypassed.

## 14.4 Wekoya DeepSeek integration and cost control

- Use the existing OpenAI-compatible Wekoya Bridge endpoint: `https://wekoya-api.wekoya.tech/v1/chat/completions`.
- Use the existing `WEKOYA_API_KEY` secret and environment injection.
- The current configured Stickman scene model is `deepseek-v4.1-flash`.
- Keep model requests separate from offline tests and manual diagnostics.
- Never print, commit or include the API key in artifacts.
- Wekoya documentation describes usage billed against a naira balance. Do not assume requests are free; check the account's available balance/pricing and obtain explicit approval before any request that may incur a charge.
- Do not reintroduce Gonka or Groq.

## 14.5 Visual and animation implementation decision

- First evaluate the current PySpine repository and its newer rewrite in an isolated test environment.
- PySpine is described by its repository as an experimental Python/Pygame sprite-attachment and hierarchical animation toolkit. Compatibility and suitability must be demonstrated by running its tests and a project-specific rig example.
- If PySpine is outdated, incompatible or insufficient, build a small custom hierarchical rig using the chosen Pygame runtime.
- The project requirement is hierarchical sprite animation with moving clothing, not loyalty to a particular third-party library.
- Pollinations generates source assets; it does not replace the rig, animation runtime or scene graph.
- The preferred rendering flow is: approved script → Wekoya scene plan → Pollinations sprites/backgrounds/props → rigged character → 30-FPS animation frames → FFmpeg MP4 → quality gate → owner review.

## 14.6 Protection rules

1. Do not create a second Stickman engine or duplicate existing scene-generation, validation, orchestration, audio or QC code.
2. Do not change or delete the legacy stock-footage renderer as part of the skeletal-animation work.
3. Do not modify Graphify or create another Graphify workflow.
4. Do not add paid services, activate billing, or spend Wekoya/Pollinations credits without explicit approval.
5. Keep API keys in GitHub Secrets and environment variables only.
6. Keep development tests offline and mocked unless a live call is explicitly approved.
7. Keep new production runs manual during development; no automatic Telegram delivery or YouTube upload from branch tests.
8. Do not merge, deploy, publish or change production routing without separate approval.
9. Update this document and the task ledger when each task is verified; never mark work complete from code inspection alone.


---

# 15. Target architecture and folder responsibilities

**Architecture decision:** Extend the existing `scripts/stickman/` Engine V2 package. Do not create a parallel `stickman_pipeline/` or a new root `main.py`. The existing `scripts/stickman/pipeline.py` remains the Stickman pipeline entry point and is extended to call new modules. The existing top-level topic, script, fact-check, voice, approval, upload and workflow systems remain the owners of those responsibilities.

The tree below is the **target architecture**, not a claim that every listed new file already exists. Items marked **[existing]** are current Engine V2 or existing repository responsibilities; items marked **[new]** are proposed additions to implement only after the relevant task is approved and tested.

```text
amazing-facts-shorts/
├── .github/
│   └── workflows/
│       ├── daily.yml                     [existing]
│       ├── script-generator.yml          [existing]
│       ├── make-video.yml                [existing]
│       ├── approve-video.yml             [existing]
│       └── graphify.yml                  [existing - DO NOT DUPLICATE/CHANGE]
│
├── data/
│   ├── topics.json                       [existing]
│   └── stickman/                         [new]
│       ├── characters.json               [new: stable character identity/config]
│       ├── asset_catalog.json             [new: reusable asset index]
│       └── presets/                       [new: visual/rig/action presets]
│
├── assets/
│   └── stickman/                         [new: reusable source visual assets]
│       ├── characters/
│       │   └── main_character/
│       │       ├── sprites/               [head, torso, upper/lower limbs, hands, feet]
│       │       ├── clothing/              [shirt, trousers, shoes, optional layers]
│       │       ├── accessories/           [hat, glasses, carried/worn items]
│       │       ├── references/            [approved character reference views]
│       │       └── rig.json               [sprite attachment and hierarchy data]
│       ├── backgrounds/
│       ├── props/
│       ├── effects/
│       └── manifests/
│
├── scripts/
│   ├── generate_script.py                [existing: Wekoya/DeepSeek script]
│   ├── factcheck.py                      [existing: factual verification]
│   ├── voice.py                          [existing: Piper voice + word timing]
│   └── stickman/
│       ├── __init__.py                   [existing or add only if required]
│       ├── scene_generate.py              [existing: Wekoya scene planner]
│       ├── schema.py                      [existing: scene data contract]
│       ├── scene.schema.json              [existing: JSON Schema]
│       ├── validate.py                    [existing: strict validation/script binding]
│       ├── pipeline.py                    [existing: central Stickman stage runner]
│       ├── render.py                      [existing: current Pillow/FFmpeg renderer]
│       ├── qc.py                          [existing: technical media quality gate]
│       │
│       ├── assets/                        [new: provider-neutral asset orchestration]
│       │   ├── __init__.py
│       │   ├── pollinations_client.py     [new: Pollinations HTTP client/retries]
│       │   ├── prompts.py                 [new: deterministic prompt templates]
│       │   ├── image_validation.py        [new: alpha/size/corruption checks]
│       │   └── catalog.py                 [new: asset manifest/cache lookup]
│       │
│       ├── character/                     [new: rig and sprite attachment]
│       │   ├── __init__.py
│       │   ├── rig_loader.py              [new: load/validate rig project]
│       │   ├── attachments.py             [new: named pivot/attachment points]
│       │   └── character_config.py        [new: character identity and clothing]
│       │
│       ├── animation/                     [new: motion and pose sampling]
│       │   ├── __init__.py
│       │   ├── keyframes.py               [new: keyframe sampling/interpolation]
│       │   ├── clips.py                   [new: walk/wave/point/sit/etc. clips]
│       │   ├── motion.py                  [new: action-to-rig controls]
│       │   └── ik.py                      [new only if selected rig needs an adapter]
│       │
│       ├── environment/                   [new: world and object composition]
│       │   ├── __init__.py
│       │   ├── scene_graph.py              [new: scene entities and hierarchy]
│       │   ├── layers.py                   [new: depth/z-order]
│       │   ├── props.py                    [new: prop placement and transforms]
│       │   └── interactions.py             [new: hand/prop/door contact rules]
│       │
│       └── audio_sync.py                  [new only if timing bridge is not already covered]
│
├── output/
│   └── stickman/
│       └── jobs/<job_id>/
│           ├── script.json                [job input snapshot]
│           ├── scene_plan.json            [validated Wekoya plan]
│           ├── asset_manifest.json        [resolved reusable/generated assets]
│           ├── rig_snapshot.json          [rig version used]
│           ├── frames/                    [temporary rendered frame sequence]
│           ├── audio/                     [job-specific narration/subtitles/effects]
│           ├── final.mp4                  [final video]
│           └── quality.json               [required quality report]
│
├── tests/
│   └── stickman/                          [new tests; keep existing tests in place]
│       ├── test_scene_contract.py
│       ├── test_asset_client_mocked.py
│       ├── test_asset_validation.py
│       ├── test_rig_hierarchy.py
│       ├── test_animation_sampling.py
│       ├── test_scene_interactions.py
│       ├── test_audio_sync.py
│       ├── test_render_integration.py
│       └── fixtures/
│
├── docs/
│   └── stickman-engine.md                 [this architecture, roadmap and audit]
│
├── requirements-stickman.txt              [existing: update only after dependency tests]
└── existing Amazing Facts files/workflows [preserve]
```

## 15.1 Folder and module ownership rules

- `scripts/stickman/scene_generate.py` owns AI scene planning. It calls the existing Wekoya integration; it does not generate images or render video.
- `scripts/stickman/schema.py`, `scene.schema.json` and `validate.py` own data contracts and validation. They must reject unknown/invalid actions and unsafe renderer instructions.
- `scripts/stickman/assets/` owns image-provider calls, prompt templates, image checks and cache/catalog logic. Only `pollinations_client.py` knows Pollinations-specific HTTP details.
- `assets/stickman/` stores reusable source art and character configuration. Generated per-video files belong under `output/stickman/jobs/<job_id>/`, not in the reusable asset library.
- `scripts/stickman/character/` owns rig loading, pivots and clothing/accessory attachment configuration. It must not own video assembly.
- `scripts/stickman/animation/` owns action clips, keyframe sampling and movement. It must not call Wekoya or Pollinations.
- `scripts/stickman/environment/` owns scene composition, layers, props and interactions. It must not generate narration or upload videos.
- `scripts/stickman/render.py` remains the existing renderer entry point. It can delegate to the rig runtime after the new renderer is proven, preserving its existing command/output contract.
- `scripts/stickman/pipeline.py` remains the one Stickman stage orchestrator. Do not add another root `main.py` or competing pipeline runner.
- `scripts/voice.py` remains the repository's voice-generation owner. Evaluate Edge-TTS behind that existing interface; do not create a second unrelated audio system.
- Existing FFmpeg assembly and `scripts/stickman/qc.py` remain the video output and quality-gate owners.
- Existing Telegram approval, YouTube upload and privacy controls remain outside the rendering engine and must not be bypassed.
- GitHub Actions schedules the pipeline; it does not contain duplicate business logic or a second renderer.

## 15.2 End-to-end data flow

```text
daily.yml (3 scheduled slots)
       |
       v
existing topic selection + duplicate protection
       |
       v
generate_script.py -- Wekoya Bridge / DeepSeek
       |
       v
factcheck.py + approved narration
       |
       +----------------------> voice.py (Piper now; Edge-TTS evaluated)
       |                               |
       v                               v
stickman/scene_generate.py         MP3 + word timings + SRT
       |                               |
       v                               |
schema.py + validate.py                 |
       |                               |
       v                               |
validated scene_plan.json               |
       |                               |
       v                               |
assets/catalog.py <---- reusable assets/character references
       |
       +---- cache hit: reuse existing approved asset
       |
       +---- cache miss: Pollinations client (approved credentials,
                         verified tier/limits, delay, bounded 429 retries)
       |
       v
asset manifest: sprites + backgrounds + props
       |
       v
character rig loader + attachment hierarchy
       |
       v
animation clips + keyframe/IK sampling
       |
       v
environment scene graph + layers + interactions
       |
       v
30-FPS frame renderer
       |
       +----------------------+
       |                      |
       v                      v
frames + scene timing     narration + subtitles + SFX
       |                      |
       +----------+-----------+
                  |
                  v
          FFmpeg MP4 assembly
                  |
                  v
       existing Stickman QC gate
                  |
           PASS / FAIL closed
                  |
             PASS only
                  |
                  v
     existing Telegram/owner approval
                  |
                  v
       existing private YouTube upload
```

## 15.3 Data contracts between stages

Every stage exchanges versioned files/data rather than relying on hidden in-memory assumptions.

| Contract | Producer | Consumer | Required content |
|---|---|---|---|
| Approved script | Existing script + fact-check | Scene planner, voice | Script ID/hash, narration, factual sources |
| Scene plan | Wekoya scene planner | Asset resolver, renderer | Scene timing, actions, background, props, dialogue alignment |
| Asset manifest | Asset resolver | Rig and environment | File paths, dimensions, alpha, asset IDs, prompt/provider metadata |
| Rig project | Character/rig tools | Animation runtime | Sprite definitions, named pivots, parent links, z-order, clothing attachments |
| Animation clip | Animation runtime | Frame renderer | Time/frame, pose channels, action identity |
| Scene graph | Environment planner | Frame renderer | Camera, layers, props, depth and interaction targets |
| Audio manifest | Existing voice pipeline | Assembler/QC | Audio paths, duration, word timings, subtitle path |
| Quality report | Existing QC | Approval workflow | PASS/FAIL, measured properties, test/version references |

Contracts must be schema-validated and versioned. No model-generated arbitrary Python, shell commands, file paths outside the job workspace or renderer code may be executed.

## 15.4 Runtime and dependency strategy

- Keep the existing production Engine V2 Pillow/FFmpeg path working while the skeletal runtime is developed.
- Treat PySpine V2 as the leading candidate because its rewrite separates core geometry/model/solver/animation from optional Pygame and Pillow renderers.
- Prefer its reusable, headless core and existing Pillow renderer for CI/export if tests confirm compatibility; use Pygame only where its runtime adds necessary value.
- Avoid requiring a graphical display in GitHub Actions. Headless rendering must be testable.
- Do not add MoviePy merely because another repository uses it. Existing FFmpeg assembly already exists; add MoviePy only if a specific missing feature is demonstrated.
- Pin tested dependency versions in the Stickman dependency file. Do not copy an external repository's entire requirements file.
- Keep image generation, Wekoya calls and TTS live requests mocked in offline CI tests.

---

# 16. External repository reuse audit

The following repositories were inspected for source structure, key implementation files and licensing evidence. The goal is to reuse compatible modules or proven algorithms, not clone an entire project and not import unnecessary dependencies.

## 16.1 SaxonRah/PySpine — strongest skeletal-runtime candidate

Repository: https://github.com/SaxonRah/PySpine  
License: MIT; root `LICENSE` inspected.

**Important discovery:** The current root README describes PySpine 0.3 as experimental and sprite-attachment based. Its `PySpine_v2/` directory is a more complete rewrite. Do not evaluate only the older version.

Inspected V2 components:
- `pyspine/core/model.py`: Sprite, AttachmentPoint, Instance, Rig, Track, Clip and Project data models.
- `pyspine/core/solver.py`: deterministic hierarchical parent-to-child world-pose solver.
- `pyspine/core/ik.py`: two-bone inverse kinematics.
- `pyspine/runtime/renderer_pygame.py`: Pygame sprite renderer.
- `pyspine/runtime/renderer_pillow.py`: headless Pillow frame renderer.
- `pyspine/core/animation.py`, geometry, validation and export modules are present in the V2 package tree.
- V2 README documents JSON projects, validation, animation sampling, PNG frame export, GIF previews and optional Pygame/Pillow runtimes.

**Reuse decision:** Adopt V2 as the first compatibility experiment. If its tests and project-specific character proof pass, prefer reusing its core project model, attachment solver, animation sampling and suitable renderer through a thin adapter. Do not copy the editor UI or bundle unrelated tools into production. Keep an option to write a small adapter/fork if the project needs clothing-specific attachment behavior.

**Risks to resolve before adoption:**
- V2 is a substantial rewrite and still needs independent compatibility testing.
- The inspected root `LICENSE` is MIT, but retain attribution and license notice if code is copied.
- Confirm exact V2 package layout, test commands, Python version and pygame-ce compatibility in an isolated branch/workspace.
- Verify sprite scaling/rotation, alpha handling, draw order, parent transforms and 30-FPS output with the actual generated character assets.
- Verify whether the current V2 IK and keyframe implementation covers the motion requirements; do not assume all desired animation features exist.

## 16.2 SyedBahjat/claude-stickman-shorts — motion and rig algorithms

Repository: https://github.com/SyedBahjat/claude-stickman-shorts  
License: MIT; root `LICENSE` inspected.

Inspected:
- `src/kit/Stick.tsx`: typed pose model, articulated limb angles, smooth walk cycle, distance-driven walk phase, natural stop/settle and two-bone IK.
- `src/kit/Props.tsx`: reusable animated props and contact-oriented scene elements.
- `src/kit/Overlays.tsx`: word-synchronized caption/HUD layout.
- `scripts/audio/decide_sfx.py`: original synthesized audio/SFX approach using NumPy and SciPy.

**Reuse decision:** Port selected algorithms and ideas into Python only where they improve the chosen rig. Especially useful: distance-driven walk cycle, stop easing, joint angle conventions, two-bone IK, props held in hands and word-timed caption behavior. Preserve attribution and MIT notice for any copied code.

**Compatibility limits:** The primary animation renderer is TypeScript/React/Remotion, not Python/Pygame. Do not add Node/Remotion to the production runtime just to reuse a walk algorithm. Reimplement/adapt only the small algorithms needed. SFX code requires NumPy/SciPy and must be tested against the current dependency budget.

## 16.3 kaomei/stickman-video-director — directing workflow and visual QA

Repository: https://github.com/kaomei/stickman-video-director  
License: MIT; root `LICENSE` inspected.

Inspected:
- `skills/directing-stickman-videos/SKILL.md`: workflow guidance for storyboard, scene intent, approval and code-driven layered animation.
- B8 approved-standard reference: emphasizes coherent character style, full-body poses, visible contact, causal action, actual motion inspection and native portrait composition.
- README describes a Code Engine using layered assets and local code animation, with scene-specific assets, captions, voiceover and SFX.

**Reuse decision:** Adapt the storyboard discipline, shot planning, contact/causal review, scene continuity and visual review checklist. It is especially useful for avoiding a sequence of unrelated poses and for planning meaningful action. We can reuse MIT-licensed code only after a specific file is inspected and shown to fit our Python architecture.

**Compatibility limits:** This is an agent skill/workflow with multiple styles and tooling paths, not a drop-in Python skeletal-animation library. Do not import its whole skill, styles or media library. The B8 visual standard is an example workflow, not automatically our chosen channel style. Inspect individual asset licenses before using any bundled audio/images.

## 16.4 saiedpod-bot/Stickman-Studio — phase orchestration and typed project models

Repository: https://github.com/saiedpod-bot/Stickman-Studio  
README advertises MIT; the expected root `LICENSE` path returned 404 during this audit, so the licence file has not been independently verified. Do not copy its source code until a valid license file or explicit grant is confirmed.

Inspected:
- `stickman_studio/models.py`: typed Scene/StoryBoard data classes and serialization.
- `stickman_studio/phases/phase4_assembly.py`: FFmpeg-based final assembly pattern.
- `stickman_studio/retry.py`: centralized retry/backoff pattern using Tenacity.
- `requirements.txt`: includes Vertex AI, Imagen, Veo, Google Cloud services, Edge-TTS, MoviePy and Streamlit.

**Reuse decision:** Study its typed phase contracts, project manifest and centralized retry structure. We already have Wekoya, Pollinations and a Pillow/FFmpeg renderer, so do not copy Vertex AI/Imagen/Veo/GCS/Streamlit dependencies or its slideshow path. No code copying until licence evidence is resolved.

## 16.5 harry0703/MoneyPrinterTurbo — media assembly and production reliability patterns

Repository: https://github.com/harry0703/MoneyPrinterTurbo  
License: MIT; root `LICENSE` inspected.

Inspected:
- `pyproject.toml` and `requirements.txt`: pinned dependency and optional-dependency strategy.
- `app/services/video.py`: MoviePy composition, audio/video clip handling, subtitle support, media utilities and temporary-file handling.

**Reuse decision:** Study its dependency pinning, optional extras, media composition and cleanup/reliability patterns. Keep our existing FFmpeg assembly unless a measured requirement proves MoviePy provides something missing. Do not import its Streamlit/FastAPI/Redis/provider stack or stock-footage workflow.

## 16.6 Reuse priority

| Priority | Repository | Reuse target | Implementation approach |
|---|---|---|---|
| 1 | PySpine V2 | Rig data model, attachment solver, keyframes, IK, renderer | Isolated compatibility experiment, then adapter if proven |
| 2 | claude-stickman-shorts | Walk cycle, foot-distance phase, stop easing, IK, prop/caption algorithms | Port selected algorithms into Python |
| 3 | stickman-video-director | Storyboard discipline, contact/causal review, visual QA | Adapt workflow/checklists; inspect any code before copying |
| 4 | Stickman-Studio | Typed phase contracts, manifests, retry pattern | Study/adapt patterns; code reuse blocked pending licence confirmation |
| 5 | MoneyPrinterTurbo | Media composition and dependency/reliability patterns | Study/adapt only where current FFmpeg path has a proven gap |

## 16.7 Legal and engineering reuse rules

1. MIT code may be copied/adapted only when the exact source file is confirmed to be covered by the repository's MIT license. Preserve copyright and license notices.
2. A repository README saying “open source” is not sufficient by itself; verify the actual license.
3. A repository's code license does not automatically license bundled images, fonts, voices, music or sound effects. Audit assets individually.
4. Do not copy entire projects or dependency files. Extract only the smallest useful module or algorithm.
5. Record source repository, source file, commit SHA, license and local destination for every copied/adapted code component.
6. Prefer adapting a tested algorithm over introducing a second runtime or duplicate orchestration framework.
7. Re-run our own tests after every port. External project tests do not prove compatibility with our renderer or GitHub Actions environment.
8. Do not use a third-party visual style, character or reference media as if it were our own. Our channel's character design and assets must be original or properly licensed.

## 16.8 Audit status and next verification actions

This audit was source inspection only; no external repository code has been copied into the production repository and no live generation API was called.

- [ ] Clone/download PySpine V2 into an isolated temporary test workspace; inspect its full tests and dependency metadata.
- [ ] Run PySpine V2 unit tests and CLI validation using the repository's intended Python runtime.
- [ ] Create a tiny test rig with head, torso, two arms, two legs and a shirt sprite; verify parent transforms and clothing alignment.
- [ ] Export a short 30-FPS PNG frame sequence using its Pillow renderer; compare with Pygame renderer if available.
- [ ] Port the distance-driven walk cycle and settle algorithm only after a matching Python unit test is written.
- [ ] Confirm the Stickman-Studio license file or obtain explicit permission before copying any source.
- [ ] Select exact reusable files and record attribution in a third-party notices document before integration.

**No code has yet been imported from these external repositories.** The first implementation experiment should be PySpine V2, because it is the closest match to our most important missing capability: a reusable hierarchical sprite rig with headless frame export.


## Stage 1.5 implementation note

The root-level `stickman_pipeline/` owns channel-level coordination only. The existing `scripts/stickman/` remains the sole video engine. The actual main workflows were inspected and recorded in `stickman-stage-1.5-architecture-plan.md`. The requested editorial slots (08:00, 12:00, 18:00) differ from the current main workflow (09:00, 15:00, 20:00 WAT); timezone confirmation is required before any cron edit. The machine-readable dependency plan is `stickman_pipeline/implementation_plan.json` and is covered by `tests/test_stickman_implementation_plan.py`.


## Stage 1.6 implementation note

The Graphify preservation audit is complete on `docs/stickman-completion-roadmap`. `.github/workflows/graphify.yml` is byte-for-byte identical to `main` (blob SHA `acffa33e9d432275b5b638f1d8c41392cc194aba`). A recursive repository-tree comparison found exactly one Graphify workflow and only two Graphify-named tracked paths: that workflow and `docs/GRAPHIFY.md`. The existing code-only workflow, weekly/manual/change triggers, read-only contents permission, artifact upload and 14-day retention remain intact. Automated offline regression tests now guard the workflow's single-file identity and key safety/output settings. GitHub Actions run #450 passed all 165 tests. See `docs/stickman-stage-1.6-graphify-audit.md`.


## Stage 4.2 — Pollinations credential boundary

- [x] Add an offline-tested, fail-closed environment reader for `POLLINATIONS_API_KEY`; accept only the documented server-side `sk_` prefix and never echo the value.
- [x] Document the exact GitHub Actions Secret name and private owner setup steps.
- [x] Keep credential handling separate from the future image client; Stage 4.3 owns requests, timeout and retry policy.
- [ ] Owner privately adds/verifies the GitHub repository Secret. The connector cannot set protected secret values, and the user must not paste the key into chat.
- [ ] Keep live image generation disabled until balance/model cost/licence are checked and the first controlled request is explicitly approved.

Evidence and limitations: [Stage 4.2 credential setup](stickman-stage-4.2-pollinations-credentials.md).


## Stage 4.3 — Pollinations image client

- Added the isolated, opt-in `scripts/stickman/assets/pollinations_client.py`; it reuses the Stage 4.2 credential reader and Python standard-library `urllib`.
- Uses the verified image endpoint, Bearer authorization, URL-encoded prompts, a 30-second default timeout, and at most three total attempts.
- Retries only connection/time-out failures and HTTP 500/502/503/504 with exponential backoff capped at two seconds. HTTP 429 and all other 4xx responses are not retried; redirects are rejected.
- Returns image bytes and safe response metadata. Error messages exclude credentials, prompt text, request URLs and raw provider details.
- Offline tests inject transport and sleep functions. Stickman unit-test Run #148 passed 244 tests in 6.53s and compileall; final Make video validation Run #553 passed 245 unittest tests in 5.707s, including all 20 client tests and 5 credential tests. See [Stage 4.3 verification](stickman-stage-4.3-pollinations-client.md).
- The client is not connected to a production workflow. No live API call or credit spend occurred. Tasks 4.4 and 4.5 remain separate and planned.


## Stage 4.8 implementation record — sprite attachment and action preview

Implemented on `docs/stickman-completion-roadmap` without changing scene schema version 1 or the approved narration/audio handoff.

- `scripts/stickman/sprite_rig.py` loads the exact 14 Stage 4.7 sprites and verifies manifest filenames, dimensions, RGBA mode and SHA-256 before rendering.
- The torso PNG already includes the hoodie sleeves. The rig therefore anchors each forearm at the sleeve cuff in the torso artwork rather than drawing the separate upper-arm sleeve PNGs over the same pixels. The separate upper-arm PNGs remain checksum-verified as part of the 14-file set.
- Glove, shoe, sleeve-cuff and limb-segment pivots are tested. Walk/run motion changes leg and forearm angles; wave raises the forearm from the existing sleeve cuff.
- `scripts/stickman/render.py` keeps the existing render/FFmpeg/QC entry points. Animated scenes use frame sequences; static scenes retain the still-image path.
- Final offline verification: Make Video validation Run #48536985282 passed 295 unittest tests and `python3 -m compileall -q scripts tests stickman_pipeline`; Stickman Run #48536985571 passed 295 pytest tests and `python -m compileall -q scripts/stickman`. The real MP4 render passed the quality gate.
- The temporary CI proof artifact is attached to [Stickman Run #48536985571](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48536985571). It is a test proof, not a production Short.
- This does not complete Stage 5's full hierarchical skeletal rig/IK or Stage 6's reusable keyframe animation engine. Stage 4 remains in progress because 4.2 still requires private owner verification and 4.9–4.12 remain planned.
