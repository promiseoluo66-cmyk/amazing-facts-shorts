# Amazing Facts Shorts — Cartoon Animation Engine Master Plan

**Status:** Planning approved; implementation has not started.
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`
**Working branch:** `docs/stickman-completion-roadmap`
**Document path:** `docs/animation/CARTOON_ANIMATION_ENGINE_MASTER_PLAN.md`
**Budget constraint:** $0. No paid services, billing, subscriptions, or paid API usage without explicit approval.

## 1. Goal

Build a reusable cartoon animation engine for Amazing Facts Shorts. The output must be genuinely animated story scenes, not a slideshow or a static character moved over a background. Characters should retain a consistent identity while changing view, pose, expression, clothing, and actions, and should interact with other characters and their environment.

The target production format is vertical 1080 × 1920 video at 30 FPS, with each Short under 59.5 seconds. These are acceptance targets, not claims that the current engine already meets them.

## 2. Source-selection decision

Use **Source 3 (the third supplied ZIP)** as the proposed primary animation foundation, subject to dependency, licence, compatibility, and render tests. Do not treat it as production-ready until a real sample MP4 has been rendered and inspected.

Use **Source 1** as a reference library for character construction, views, movement, crowds, world-building, camera work, and quality assurance.

Use **Source 2 (the first ZIP and its SKILL.md)** as a reference for renderer organisation, browser-based rendering, scene timing, contact sheets, example story structure, and video finishing.

Do not merge three complete engines or maintain duplicate implementations. Select and adapt individual components only after checking their interfaces and licences.

### 2.1 Source 1 — GitHub reference

Repository: https://github.com/mromidev/claude-animated-shorts

Candidate material to inspect and adapt:

| Source component / concept | Intended use |
|---|---|
| `toon.ts` | Procedural character drawing, body construction, facial features, clothing and accessories |
| `cast.ts` | Reusable character configurations, appearance variation and crowd/cast management |
| `bodyFront()` / `bodySide()` | Reference for view-specific front and side character construction |
| Expression and blinking logic | Facial expression states and natural blinking |
| Walking-cycle mathematics | Foot trajectory, support/swing legs, knee bend, torso lean and arm swing |
| `world.ts`, `build.ts`, `paint.ts`, `lights.ts` | Environment composition, buildings, textures, lighting and atmosphere |
| `story.ts` and shot organisation | Story-driven shot and camera planning |
| QA scripts | Ideas and checks for frozen frames, black/white frames, jumps, dimensions, frame rate and audio |

Important constraints:
- Inspect the current upstream files and exact interfaces before adapting them.
- Check the repository and dependency licences before copying code or assets.
- A front-facing drawing must not simply be rotated to fake a side view. Side, three-quarter and back views require view-aware drawing or assets.
- The source's 3D world and camera techniques are references; the selected project may use a 2D Canvas character renderer. Do not introduce a second world renderer without a demonstrated need.

### 2.2 Source 2 — First ZIP and SKILL.md

Candidate files and techniques:

| File | Intended use |
|---|---|
| `engine/main.js` | Renderer and scene organisation reference |
| `engine/motion.js` | Animation organisation and movement patterns |
| `engine/paint.js` | Drawing and painting techniques |
| `engine/roman.js` | Supporting engine logic, after dependency and role inspection |
| `tools/render.mjs` | Browser-based rendering workflow |
| `tools/timing.py` | Scene timing and duration calculations |
| `tools/sheet.py` | Contact-sheet generation for visual review |
| `tools/finish.sh` | Video finishing workflow, after command and dependency inspection |
| `example/soldier/story.js` | Example story and scene-action organisation |
| `SKILL.md` | Workflow guidance, but verify every instruction against files that actually exist |

Known cautions from the initial inspection:
- The ZIP was not fully self-contained; a character-base dependency was missing and setup attempted to fetch it.
- The skill instructions referenced an audio mixer file that was not present in that ZIP.
- Verify the exact current archive contents before relying on these observations; do not silently assume a later or different archive is identical.
- Do not copy incomplete setup instructions without resolving and pinning dependencies.

### 2.3 Source 3 — Proposed primary foundation

Use the third supplied ZIP as the proposed main engine after inspecting its exact archive contents.

Candidate areas to retain, subject to verification:
- Character drawing and appearance configuration.
- Character cast/preset definitions.
- Animation and movement.
- Scene and environment construction.
- Story/shot organisation.
- Music and sound-effect generation.
- Audio mixing and final video processing.
- Rendering utilities.

Before adoption, verify:
1. Exact archive filename, file tree, entry points and module imports.
2. Runtime and package versions; pin dependencies.
3. Missing local files, network downloads and external assets.
4. Licence and permitted reuse of code, fonts, models, textures and audio.
5. Whether rendering works in a clean, free GitHub Actions runner.
6. Whether the output is actually 1080 × 1920 at 30 FPS.
7. Actual render time, memory use, artifact size and reliability.
8. Audio dependencies and whether the example audio path runs end to end.

No claim of a working renderer is made until an MP4 is generated and visually and technically inspected.

## 3. Character-view requirement

Every reusable character must support these four views:

1. **Front:** facing the camera.
2. **Side:** facing left and right.
3. **Three-quarter:** facing diagonally toward or away from the camera.
4. **Back:** facing away from the camera.

View changes must preserve identity: head shape, face, hair, clothing, colours, proportions and accessories. The system must support transitions between views rather than abruptly swapping unrelated drawings.

Canvas 2D is acceptable for drawing and compositing characters. It does not automatically provide 3D rotation or new viewpoints. Each view must be represented by view-specific drawing logic/assets and compatible poses. Do not claim true 3D rotation from a 2D sprite or Canvas drawing.

## 4. Target architecture

Keep the existing Amazing Facts research, script, fact-checking, voice, approval and delivery pipeline. The new animation engine should replace or improve only the animation/rendering stage after it passes acceptance tests.

Proposed flow:

1. Topic research and selection.
2. Verified fact and script generation.
3. Script-to-scene/action breakdown.
4. Character, view, pose and environment selection.
5. Character animation and scene rendering.
6. Voice, dialogue, music and sound effects synchronisation.
7. Video and audio quality checks.
8. Human approval through the existing approval workflow.
9. Private upload through the existing approved workflow.

Do not duplicate the existing Graphify workflow or create a competing research, script, approval or delivery system.

## 5. Development stages and deliverables

Each stage must have a testable deliverable. A stage is not complete merely because code was written or a workflow was created.

### Stage 1 — Foundation inspection and dependency audit
- Inventory the third ZIP and both reference sources.
- Inspect setup scripts, entry points, imports, assets and configuration.
- Check licences and attribution requirements.
- Identify dependencies that require network access.
- Pin compatible versions and document free-runner requirements.
- Establish a reproducible isolated proof-of-render workflow.

**Deliverable:** Source inventory, reuse matrix, dependency/licence report and reproducible test plan.

### Stage 2 — Character drawing foundation
- Implement or adapt head, face, torso, arms, hands, legs and feet.
- Add clothing, hair, hats, accessories and props.
- Define reusable character configuration and stable identity.
- Generate a still/contact sheet for review.

**Deliverable:** One complete, recognisable character with configurable appearance.

### Stage 3 — Four-view character system
- Implement front, left/right side, three-quarter and back views.
- Keep identity and costume consistent across views.
- Define view transitions and supported camera directions.
- Test missing/unsupported view handling.

**Deliverable:** A labelled character turnaround sheet and view-transition test.

### Stage 4 — Body movement and actions
- Implement idle, walk, run, turn, sit and basic gestures.
- Adapt walking-cycle mathematics where compatible.
- Test left/right movement, foot contact, balance and repeated cycles.
- Add object interaction only after basic movement is stable.

**Deliverable:** A continuous movement sample with no obvious foot sliding or frozen limbs.

### Stage 5 — Facial animation
- Implement blinking and eye direction.
- Implement expression states: happy, sad, angry, scared, surprised and confused.
- Implement speech mouth movement and timing.
- Evaluate whether phoneme/viseme-level lip-sync is feasible; do not promise it until tested.

**Deliverable:** A talking character with expression changes and timed mouth movement.

### Stage 6 — Appearance variation
- Add reusable hair, outfit, colour, hat, accessory and prop configurations.
- Ensure variants do not break the character rig or view consistency.
- Create a small set of distinct test characters.

**Deliverable:** Several visually distinct characters using one shared system.

### Stage 7 — Multiple characters and crowds
- Place multiple characters in one scene.
- Support different positions, views, actions and movement directions.
- Add simple interaction and crowd behaviours.
- Avoid excessive duplicate drawing/render work where reuse is safe.

**Deliverable:** A multi-character scene with distinguishable characters and coordinated actions.

### Stage 8 — Environments and camera
- Build reusable backgrounds, rooms, streets and outdoor settings.
- Add props and interaction points.
- Add camera framing, close-ups, wide shots, tracking and transitions.
- Test that characters remain correctly layered and grounded in scenes.

**Deliverable:** A multi-shot scene with character/environment interaction.

### Stage 9 — Story, voice and audio
- Convert a validated script into timed scenes and actions.
- Synchronise narration and dialogue with scene timing.
- Add sound effects and background music.
- Mix audio and verify loudness, clipping and silence.
- Preserve existing voice-generation decisions and API safeguards.

**Deliverable:** A short animated story with synchronised voice and sound.

### Stage 10 — Rendering and quality assurance
- Produce 1080 × 1920 vertical MP4 at 30 FPS.
- Keep the finished Short under 59.5 seconds.
- Check black/white frames, frozen scenes, abrupt jumps and missing frames.
- Check dimensions, frame rate, duration, audio stream, loudness and silence.
- Generate contact sheets and inspect the actual MP4.
- Measure render time and memory on the intended free runner.

**Deliverable:** A technically checked and visually approved sample MP4, with test logs and measured resource use.

### Stage 11 — Integration with Amazing Facts Shorts
- Connect the scene breakdown to the existing script output.
- Preserve research and fact-check gates.
- Connect the new renderer to the existing voice/render handoff.
- Preserve quality verdict and approval safeguards.
- Preserve Telegram delivery and private-upload behaviour.
- Avoid duplicate workflows and Graphify changes.

**Deliverable:** One end-to-end test job that produces an approval-ready video artifact without publishing it.

### Stage 12 — Final acceptance and production-readiness
- Test multiple topics, scene types, characters and environments.
- Test failures, retries and incomplete assets.
- Verify reproducibility and artifact integrity.
- Confirm free GitHub Actions minutes and storage are sufficient for the planned workload.
- Evaluate whether three videos per day are practical within free limits.
- Document known limitations and recovery steps.

**Deliverable:** Evidence-based production-readiness report. Do not claim three videos per day until measured.

## 6. Acceptance checklist

The engine is not accepted until evidence demonstrates:

- [ ] Same character identity across front, side, three-quarter and back views.
- [ ] Left/right walking and turning work.
- [ ] Blinking and multiple facial expressions work.
- [ ] Speech mouth movement is timed to dialogue.
- [ ] Clothing, hair, accessories and props remain consistent.
- [ ] Multiple characters can share a scene.
- [ ] Characters can interact with scene objects/environments.
- [ ] Camera framing and scene transitions work.
- [ ] Voice, music and sound effects are synchronised and audible.
- [ ] MP4 is 1080 × 1920, 30 FPS and under 59.5 seconds.
- [ ] Automated visual/audio checks pass.
- [ ] A human has inspected the contact sheet and actual MP4.
- [ ] A clean free-runner execution has been measured.
- [ ] Existing research, fact-checking and approval safeguards remain intact.

## 7. Project safeguards

- Budget remains $0 unless the user explicitly approves otherwise.
- Do not enable billing, paid APIs, subscriptions or paid services without explicit approval.
- Do not expose API keys, tokens or other secrets in logs, commits or artifacts.
- Do not publish, deploy, merge, upload publicly or perform irreversible external actions without explicit approval.
- Do not modify the main branch during the prototype phase.
- Work on the approved documentation/feature branch and keep prototype changes isolated.
- Do not delete existing sprite assets or working pipeline features until the replacement is verified.
- Do not mark a stage complete without test evidence and, where visual output is involved, actual visual inspection.
- Record exact file paths, commit IDs, test commands, results and known limitations.
- Do not work on Gonka Router; the current model-routing direction remains Wakoya Router API with DeepSeek.
- Preserve the existing Graphify workflow; do not duplicate or alter it.

## 8. Immediate next action

Begin Stage 1 only:
1. Re-open and inventory the exact third ZIP and both reference sources.
2. Compare the actual files against the reuse tables above.
3. Check licences, dependencies, network downloads and missing assets.
4. Identify the smallest sample scene that can prove the renderer works.
5. Run that sample in an isolated free environment and inspect the resulting MP4.
6. Report measured results and blockers before requesting approval for implementation.

**Current status:** This document records the agreed plan and source-selection direction. No animation-engine implementation, rendering benchmark or production acceptance is implied by saving this document.
