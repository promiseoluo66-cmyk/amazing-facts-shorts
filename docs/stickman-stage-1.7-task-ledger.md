# Stickman Master Task Ledger — Stage 1.7

**Stage 1.7: COMPLETE.** CI run #452 passed on implementation commit `d77899d077685600e9da03acb13fd409f3f32def`. [Run evidence](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48072851256). Branch: `docs/stickman-completion-roadmap`. Stage 2 is complete (Run #471; evidence: [Stage 2 completion record](stickman-stage-2-completion.md)). Stage 3 has begun with task 3.1 verified as pre-existing; task 3.2 is next.

## Rules

This consolidates numbered tasks from `docs/stickman-engine.md`. The architecture remains the design source; `stickman_pipeline/task_ledger.json` is the machine-readable status/dependency index. This is not permission to implement all stages.

A task is complete only after source inspection, relevant offline tests, CI evidence and acceptance review. Historical checked boxes are not newly verified merely by copying their status; reconcile their linked evidence. Future work remains planned.

## Stage dependencies

- **Stage 1.7 — Master task ledger and gates:** in_progress; depends on Stage 1.2, Stage 1.3, Stage 1.4, Stage 1.5, Stage 1.6.
- **Stage 2 — Research, niche selection and script contract:** complete; Run #471 on commit `0155de6028b9d5f7ac42e30812929a9b5789d49d`; see [Stage 2 completion record](stickman-stage-2-completion.md).
- **Stage 3 — Visual scene planning with Wekoya DeepSeek:** in_progress; task 3.1 verified by existing code/tests; task 3.2 is next.
- **Stage 4 — Pollinations image and sprite asset engine:** not_started; depends on Stage 3.
- **Stage 5 — Continuous animation and scene interaction:** not_started; depends on Stage 4.
- **Stage 6 — Audio and subtitle synchronization:** not_started; depends on Stage 2, Stage 5.
- **Stage 7 — Video assembly and quality assurance:** not_started; depends on Stage 3, Stage 5, Stage 6.
- **Stage 8 — Three daily end-to-end jobs:** not_started; depends on Stage 7.
- **Stage 9 — Owner review and delivery:** not_started; depends on Stage 8.
- **Stage 10 — Skeletal rig and clothed character construction:** not_started; depends on Stage 9.
- **Stage 11 — Character animation and motion engine:** not_started; depends on Stage 10.
- **Stage 12 — Animated environments and object interaction:** not_started; depends on Stage 11.
- **Stage 13 — Narration, subtitles, sound, rendering, QA, orchestration, scheduling and delivery:** not_started; depends on Stage 12.

Stages 2–9 are the high-level delivery sequence. The detailed roadmap's numbered implementation tasks (including skeletal rig, animation, environments, audio, rendering, QC, orchestration, schedule and delivery) are preserved below by exact task ID.

## Stage 2 / Stage 3 status and evidence

See [Stage 2 completion evidence](stickman-stage-2-completion.md). Task 3.1 is verified as existing implementation; Stage 3 is active and task 3.2 is the next implementation item. Detailed stage numbering is aligned with `docs/stickman-engine.md` (Stage 3 scene planning; Stage 4 Pollinations assets).

## Ownership

- `stickman_pipeline/`: channel configuration, job state and adapters; not a second renderer.
- `scripts/stickman/`: sole scene/validation/rig/animation/render/QC engine.
- Existing root scripts own research, script, fact-check, voice and approval.
- `.github/workflows/`: thin triggers and CI.
- Graphify, approval, private upload and privacy controls remain intact.

## Task index

- **1.1 — Record the exact base commit and branch before implementation.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **1.2 — Map all existing Stickman source files, schemas, tests, workflows and output contracts. Evidence: [Stage 1.2 inventory](stickman-stage-1.2-inventory.md); dedicated package boundary: [stickman_pipeline/README.md](../stickman_pipeline/README.md).** — historically checked; reconcile evidence. Tests/evidence and actual implementation paths must be verified before status changes.
- **1.3 — Identify reusable Engine V2 components and implement the thin adapter. Evidence: [Stage 1.3 reuse assessment](stickman-stage-1.3-reuse-assessment.md); adapter and offline tests in stickman_pipeline/engine_v2.py and tests/test_stickman_pipeline_adapter.py. GitHub Actions run #446 is the required verification gate.** — historically checked; reconcile evidence. Tests/evidence and actual implementation paths must be verified before status changes.
- **1.4 — Audit all existing branches and open Stickman pull requests; classify reusable, merged and obsolete work. Evidence: docs/stickman-stage-1.4-branch-audit.md.** — historically checked; reconcile evidence. Tests/evidence and actual implementation paths must be verified before status changes.
- **1.5 — Reconcile this architecture with the executable workflows, package ownership and dependency-ordered implementation plan. Evidence: docs/stickman-stage-1.5-architecture-plan.md; dependency plan/tests in stickman_pipeline/implementation_plan.json and tests/test_stickman_implementation_plan.py. GitHub Actions run #449 passed all 160 tests. Evidence: [Stage 1.5 architecture plan](stickman-stage-1.5-architecture-plan.md) and `stickman_pipeline/implementation_plan.json`.** — historically checked; reconcile evidence. Tests/evidence and actual implementation paths must be verified before status changes.
- **1.6 — Confirm that Graphify remains untouched and is not duplicated. Evidence: [Stage 1.6 Graphify preservation audit](stickman-stage-1.6-graphify-audit.md); workflow blob SHA matches `main` (`acffa33e9d432275b5b638f1d8c41392cc194aba`), with one Graphify workflow and no duplicate Graphify paths.** — historically checked; reconcile evidence. Tests/evidence and actual implementation paths must be verified before status changes.
- **1.7 — Create a task ledger with evidence, tests, dependencies and approval gates.** — completed. Tests/evidence and actual implementation paths must be verified before status changes.
- **2.1 — Keep Wekoya Bridge as the OpenAI-compatible DeepSeek connection.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **2.2 — Reuse `WEKOYA_API_KEY` through GitHub Secrets/environment variables only.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **2.3 — Keep the approved DeepSeek model configurable and explicitly allow-listed.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **2.4 — Generate scripts with title, hook, narration, scene text, visual hints and factual claims.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **2.5 — Preserve source URLs and evidence for every factual claim.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **2.6 — Require scene text to match the approved narration exactly.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **2.7 — Validate the script JSON before any downstream stage.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **2.8 — Prevent duplicate topics and scripts.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **2.9 — Repair the topic-queue exhaustion condition so the schedule does not stop when no topics are marked Ready.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **2.10 — Keep model calls bounded, diagnostics safe and failures closed.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **3.1 — Preserve the compact enum-based model response instead of asking the model to generate arbitrary code or free-form renderer instructions.** — complete; existing implementation and regression tests verified in Run #471. Tests/evidence and actual implementation paths must be verified before status changes.
- **3.2 — Extend the scene contract to describe character actions, facing, expressions, props, environment, depth/layer order and interaction targets.** — in_progress (next implementation task). Tests/evidence and actual implementation paths must be verified before status changes.
- **3.3 — Add explicit actions needed by the story, such as walking, waving, pointing, holding, sitting, standing and object interaction.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **3.4 — Keep exact geometry, rig transforms and rendering decisions under Python control.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **3.5 — Bind every scene plan to the exact approved script using the existing SHA-256 validation.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **3.6 — Add schema and regression tests for every new field and action.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **3.7 — Keep live Wekoya comparisons and model requests behind explicit approval.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.1 — Verify the current Pollinations endpoint, authentication method, Seed-tier limits and usage terms.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.2 — Store the Pollinations credential in a GitHub Secret; never commit or log it.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.3 — Build a separate asset-generation client with timeouts and bounded retries.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.4 — Apply the requested five-second delay between image requests.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.5 — Handle HTTP 429 using bounded backoff and provider retry guidance.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.6 — Generate a consistent master character design.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.7 — Generate separate transparent sprites for head, torso, upper/lower arms, hands, upper/lower legs and feet as required by the rig.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.8 — Generate clothing pieces and accessories that can be attached to the corresponding body parts.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.9 — Generate reusable backgrounds, props and environment assets.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.10 — Validate dimensions, alpha transparency, image format and file integrity.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.11 — Store asset metadata, prompt/version information and character identity references.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **4.12 — Reuse existing assets where possible instead of regenerating them for every scene.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **5.1 — Inspect the current `SaxonRah/PySpine` implementation, including its newer rewrite, dependencies and licence.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **5.2 — Verify compatibility with the repository's selected Python and Pygame versions.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **5.3 — Run its own offline examples/tests in an isolated experiment before integration.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **5.4 — Confirm that its sprite attachment-point hierarchy can support our character and clothing requirements.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **5.5 — If unsuitable, implement a lightweight custom rig using Pygame transforms and rotation math.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **5.6 — Define a root/torso hierarchy with neck, head, shoulders, elbows, wrists, hips, knees and ankles.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **5.7 — Attach sprites to named pivots and parent bones.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **5.8 — Attach shirts, trousers, shoes, hats and accessories to the correct body parts.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **5.9 — Preserve draw order and attachment transforms as parents move.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **5.10 — Add rig validation, JSON serialization and deterministic reload tests.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.1 — Implement keyframe sampling and interpolation.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.2 — Implement reusable walk and run cycles.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.3 — Implement waving, pointing, explaining and thinking gestures.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.4 — Implement sitting, standing, jumping and celebration.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.5 — Add inverse kinematics if needed for hand/foot targets.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.6 — Prevent foot sliding and preserve ground contact.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.7 — Support transitions and blending between actions.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.8 — Make clothing and accessories follow body movement.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.9 — Drive action timing from the validated scene plan and narration timing.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.10 — Render continuous frames at exactly 30 FPS.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **6.11 — Add deterministic motion tests and visual regression fixtures.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **7.1 — Add a scene graph for characters, props and environment layers.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **7.2 — Support background, middle-ground and foreground ordering.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **7.3 — Implement camera movement and scene transitions.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **7.4 — Add depth-aware placement so the character can pass behind or in front of objects.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **7.5 — Add lighting and grounded shadows where supported by the renderer.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **7.6 — Implement object attachment and holding.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **7.7 — Implement defined interactions such as opening a door, picking up an object or pointing at a diagram.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **7.8 — Validate contact points and interaction timing.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **7.9 — Keep all scene elements within the safe vertical frame.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **8.1 — Evaluate Edge-TTS reliability, voice quality, output format and free-use constraints.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **8.2 — Implement Edge-TTS narration generation if it meets the project requirements.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **8.3 — Preserve Piper as a tested fallback until migration is verified.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **8.4 — Generate valid SRT subtitles and accurate timing data.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **8.5 — Synchronize scene actions with narration.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **8.6 — Add sound effects for meaningful character/environment actions.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **8.7 — Balance narration, effects and optional background music.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **8.8 — Test audio duration, missing segments and synchronization.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **9.1 — Render animation frames from the skeletal runtime.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **9.2 — Verify exact 1080 × 1920 dimensions and 30 FPS.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **9.3 — Assemble frames and audio with FFmpeg; use MoviePy only if a tested need justifies the dependency.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **9.4 — Add subtitles using the approved subtitle timing.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **9.5 — Encode H.264 MP4 with AAC audio.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **9.6 — Enforce the under-59.5-second Shorts limit.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **9.7 — Write through temporary files and replace final outputs only after successful encoding.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **9.8 — Preserve the established output paths used by approval and upload workflows.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.1 — Check file existence, codec, dimensions, FPS and duration.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.2 — Check audio stream and synchronization.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.3 — Detect black frames, blank scenes and render corruption.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.4 — Verify that the character is visible and within frame bounds.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.5 — Verify that the character actually changes pose/moves across frames.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.6 — Check sprite attachment and clothing alignment using deterministic fixtures.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.7 — Check scene transitions and object interactions.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.8 — Check narration/subtitle agreement and fact-check status.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.9 — Produce a detailed `output/quality.json` report.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.10 — Fail closed if any required check is missing or fails.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **10.11 — Require owner visual review before any upload.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **11.1 — Connect the existing script, fact-check, scene, asset, rig, animation, audio, render and QC stages.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **11.2 — Keep the orchestration idempotent so reruns do not duplicate a video.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **11.3 — Track each video's job ID and stage status.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **11.4 — Add bounded retries only for safe transient failures.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **11.5 — Save useful diagnostics without credentials or raw secret data.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **11.6 — Resume from safe checkpoints where possible.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **11.7 — Clean temporary files without deleting approved outputs.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **11.8 — Preserve the existing Telegram notification and approval handoff.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **12.1 — Preserve the existing three daily Nigeria-time schedule slots unless the owner changes them.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **12.2 — Connect scheduled topic/script jobs to complete video production only after the full pipeline is verified.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **12.3 — Ensure three jobs use unique job IDs and do not overwrite shared outputs.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **12.4 — Use safe concurrency and isolated per-job working directories.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **12.5 — Verify GitHub Actions runtime, artifact retention and storage limits.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **12.6 — Verify Wekoya and Pollinations account limits before enabling daily production.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **12.7 — Test one complete job first, then a controlled multi-job run.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **12.8 — Monitor failures and prevent repeated API calls or duplicate uploads.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **13.1 — Reuse the existing Telegram approval and private-upload safeguards.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **13.2 — Generate and validate title, description, tags and thumbnail.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **13.3 — Deliver the completed video for owner review.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **13.4 — Verify the approval record before upload.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **13.5 — Upload privately only after the existing approval process authorizes it.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **13.6 — Verify the uploaded video's metadata and processing status.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **13.7 — Keep public publishing disabled until separately authorized and eligible.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.
- **13.8 — Run a monitored production trial before enabling the full daily schedule.** — planned. Tests/evidence and actual implementation paths must be verified before status changes.

## Global approval gates

1. No paid usage, billing activation or live generation request without explicit approval and verified current limits.
2. No timezone/cron changes until timezone is confirmed.
3. No external provider calls in offline CI.
4. No merge, deploy, release, production dispatch, external message, YouTube upload or public publishing without explicit approval.
5. No duplicate engine, Graphify workflow, audio pipeline, renderer or pipeline entry point.
6. Approved narration and factual evidence remain authoritative; models cannot add claims.
7. QC fails closed; real render/motion/audio evidence required when relevant.
8. Preserve owner review and private-upload safeguards.
9. Inspect actual files and current branch before each stage; target architecture paths are not proof files exist.

## Evidence documents

- `docs/stickman-engine.md` — task descriptions, roadmap, architecture and repository audit.
- `docs/stickman-master-architecture.md` — module ownership and data flow.
- `stickman_pipeline/implementation_plan.json` — existing dependency plan.
- Stage records 1.2–1.6 — inventory, reuse, branch audit, architecture reconciliation and Graphify preservation.
