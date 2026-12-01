# Scene Generation V2 Implementation Plan

> **For agentic workers:** Use the test-driven-development workflow. Each task is independently verifiable.

**Goal:** Replace verbose AI scene-object generation with compact visual decisions that Python expands into the existing validated scene format.

**Architecture:** A new `scene_generate.py` sends a compact enum-only schema and approved per-scene text/visual hints to one allow-listed model. Python validates and deterministically expands the decisions, then applies the unchanged production validator.

**Tech Stack:** Python 3.12, jsonschema Draft 2020-12, urllib, pytest.

**Spec:** `docs/superpowers/specs/2026-12-01-scene-generation-v2-design.md`

## Global Constraints
- Do not change approved narration or facts.
- Keep the existing version-1 production schema and validator authoritative.
- One request, no retries, max 1,200 completion tokens, 60-second timeout, 64 KiB response cap.
- No live API call in implementation or offline tests.
- Stock-footage Engine 1 remains default; no Telegram or YouTube publishing.

## Review Focus
- A model returns valid compact JSON but changes, omits or reorders scene indices.
- A model returns an unknown prop, pose, layout or extra key.
- A scene contains no visible character or prop.
- Connector count exceeds available prop links or has invalid geometry.
- A model response is truncated, oversized, malformed or includes duplicate JSON keys.

---

### Task 1: Compact decision contract and deterministic expansion

**Files:**
- Create: `scripts/stickman/scene_generate.py`
- Test: `tests/test_stickman_scene_generate.py`
- Modify: `.github/workflows/stickman-unit-tests.yml`
- Modify: `scripts/stickman/README.md`
- Modify: `docs/stickman-engine.md`

**Interfaces:**
- `build_request_payload(approved_script, model) -> dict`
- `materialize_scene_plan(decisions, approved_script, script_sha256) -> dict`
- `generate_scene_plan(approved_script, script_sha256, api_key=None, model=None) -> (plan_or_none, safe_report)`

- [x] Add offline tests first and confirm the new module is absent.
- [x] Implement compact schema/prompt, strict response parsing, deterministic geometry, and production validation.
- [x] Test malformed output, invalid enums, missing/reordered scenes, no-visual scenes, script immutability, and a mocked one-request success.
- [x] Run full pytest suite and compile checks.
- [x] Update architecture/status documentation with measured offline results only.

## Verification
Run `python -m pytest -q` and `python -m compileall -q scripts/stickman`. No live API credentials are used. A later live test requires separate explicit approval.


## Completed verification

- GitHub Actions run: `46620783003` — `python -m pytest -q`: **92 passed in 0.66s**.
- `python -m compileall -q scripts/stickman`: passed.
- The separate Make video workflow's validation job also passed; its video job was skipped. No video was generated.
- All scene-generation HTTP tests use mocked responses. No AI provider call or API credit was used.
