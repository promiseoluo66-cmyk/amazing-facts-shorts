# Stage 4.6 Master Character Design Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Define one stable master character prompt and a safe, opt-in adapter that delegates generation to the existing Pollinations client.

**Architecture:** Add a focused module under `scripts/stickman/assets/`; it owns only the master character identity and prompt. It must inject and reuse `PollinationsImageClient`, leaving networking, credentials, retries, pacing and rendering with their current owners.

**Tech Stack:** Python standard library; existing Pollinations client; unittest/pytest; GitHub Actions offline validation.

**Spec:** `docs/superpowers/specs/2026-12-09-master-character-design.md`

## Global Constraints

- Work only on `docs/stickman-completion-roadmap`; do not modify `main`.
- Do not add a dependency or a second image client/renderer.
- No live Pollinations request, credential access, account lookup or credit spend.
- No production workflow integration or external side effect.
- Require an injected client; importing the module must be side-effect free.
- Preserve Stage 4.3–4.5 client behavior.

## Review Focus

- Non-client values or `None` passed as the client: reject clearly before any call.
- Client raises `PollinationsClientError`: propagate the safe typed error without wrapping or exposing prompt/credentials.
- Client returns an unexpected response object: adapter must pass it through unchanged; response validation is Stage 4.10.
- Repeated prompt-builder calls: return exactly the same canonical prompt.
- Import/build-prompt path: must not instantiate a client or access credentials.

---

### Task 1: Canonical master character prompt and opt-in adapter

**Files:**
- Create: `scripts/stickman/assets/master_character.py`
- Create: `tests/test_master_character.py`
- Create: `docs/stickman-stage-4.6-master-character.md`
- Modify: `stickman_pipeline/task_ledger.json` only after final verification

**Interfaces:**
- Consumes: `PollinationsImageClient.generate_image(prompt: str) -> PollinationsImageResponse`
- Produces: `MASTER_CHARACTER_ID: str`, `build_master_character_prompt() -> str`, and `generate_master_character_design(client: PollinationsImageClient) -> PollinationsImageResponse`

- [x] **Step 1: Write failing tests** for the stable ID/prompt, required visual identity constraints, exact single delegation, response identity passthrough, invalid client rejection and typed client-error propagation.
- [x] **Step 2: Run the focused tests** and confirm they fail because the module/interface does not exist.
- [x] **Step 3: Implement the smallest adapter** using one fixed canonical prompt and the existing client; require explicit client injection.
- [x] **Step 4: Run focused tests** and confirm all new tests pass.
- [x] **Step 5: Run the complete offline regression suite and compilation** using the repository's existing GitHub Actions validation workflows; confirm no provider/video-production job ran.
- [x] **Step 6: Review the diff**, write the Stage 4.6 evidence document, and update only task 4.6 in the task ledger after final GREEN evidence.
- [x] **Step 7: Commit the implementation and evidence** on the working branch only.

## Completion boundary

The code contract can be offline-verified, but the actual master reference image is not generated in this task because live provider calls and credits are not approved and Stage 4.2 remains owner-action-required. Do not mark task 4.6 fully complete until a controlled reference image is generated and reviewed under a separate explicit approval.


**Execution result:** Offline implementation, full regression tests, compilation, evidence document and task-ledger reconciliation are complete. The real master image is intentionally pending owner action; task 4.6 remains `owner_action_required` until a separately approved live generation and visual review.
