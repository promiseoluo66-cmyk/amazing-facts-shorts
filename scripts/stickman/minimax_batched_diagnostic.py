"""MiniMax-only batched scene diagnostic; no video or production artifacts are written.

Requests small, ordered scene batches to avoid truncating a complete multi-scene
JSON document. Each batch is validated before it is accepted; the combined plan
is then checked by the production validator.
"""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from jsonschema import Draft202012Validator

from scripts.stickman.model_test import API_URL, MAX_RESPONSE_BYTES
from scripts.stickman.scene_benchmark import SCRIPT, _usage
from scripts.stickman.validate import validate_scene_plan, SceneValidationError

MODEL = "MiniMaxAI/MiniMax-M2.7"
BATCH_SIZE = 2
BATCH_MAX_TOKENS = 1800
TIMEOUT_SECONDS = 90


def _compact_scene_schema(schema, count):
    return {
        "$schema": schema["$schema"],
        "type": "array",
        "minItems": count,
        "maxItems": count,
        "items": {"$ref": "#/$defs/scene"},
        "$defs": schema["$defs"],
    }


def _extract_content(payload):
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return None, None
    choice = choices[0]
    message = choice.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, list):
        content = "".join(
            part.get("text", "") for part in content
            if isinstance(part, dict) and isinstance(part.get("text", ""), str)
        )
    return (content if isinstance(content, str) else None,
            choice.get("finish_reason") if isinstance(choice.get("finish_reason"), str) else None)


def _post_batch(api_key, batch_scenes, indices, digest, batch_number):
    schema = json.loads(Path("scripts/stickman/scene.schema.json").read_text(encoding="utf-8"))
    batch_schema = _compact_scene_schema(schema, len(batch_scenes))
    system = (
        "Return ONLY a JSON array of visual scene objects matching the supplied schema. "
        "No markdown, narration, captions, commentary or extra keys. Make exactly the "
        "requested number of scenes and preserve each requested script_scene_index. "
        "Use simple visuals, normally 1-2 props per scene. Never add facts."
    )
    user = json.dumps({
        "batch": batch_number,
        "required_indices": indices,
        "scene_schema": batch_schema,
        "approved_script_scenes": [
            {"script_scene_index": i, **SCRIPT["scenes"][i]} for i in indices
        ],
    }, ensure_ascii=False, separators=(",", ":"))
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": 0,
        "max_tokens": BATCH_MAX_TOKENS,
    }, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(API_URL, data=body, headers={
        "Authorization": "Bearer " + api_key.strip(),
        "Content-Type": "application/json",
        "Accept": "application/json",
    }, method="POST")
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status = int(response.status)
            raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            return None, {"batch": batch_number, "indices": indices, "http_status": status,
                          "latency_ms": round((time.monotonic()-started)*1000),
                          "error": "response_too_large", "finish_reason": None, "usage": None}
        envelope = json.loads(raw.decode("utf-8"))
        content, finish_reason = _extract_content(envelope) if isinstance(envelope, dict) else (None, None)
        usage = _usage(envelope) if isinstance(envelope, dict) else None
        if status < 200 or status >= 300:
            error = "http_error"
            parsed = None
        elif content is None:
            error, parsed = "missing_model_content", None
        else:
            try:
                parsed = json.loads(content)
                if not isinstance(parsed, list):
                    error = "batch_root_not_array"
                    parsed = None
                else:
                    error = None
                    Draft202012Validator(batch_schema).validate(parsed)
                    if [s.get("script_scene_index") for s in parsed if isinstance(s, dict)] != indices:
                        raise ValueError("batch indices mismatch")
            except json.JSONDecodeError:
                error, parsed = "json_incomplete_or_invalid", None
            except Exception as exc:
                error = "batch_schema_or_index_invalid"
                parsed = None
        report = {
            "batch": batch_number, "indices": indices, "http_status": status,
            "latency_ms": round((time.monotonic()-started)*1000),
            "finish_reason": finish_reason, "response_characters": len(content) if content is not None else None,
            "completion_tokens": usage.get("completion_tokens") if usage else None,
            "batch_valid": error is None, "error": error,
        }
        return parsed, report
    except urllib.error.HTTPError as exc:
        error, status = "http_error", int(exc.code)
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", None)
        error, status = ("network_timeout" if isinstance(reason, TimeoutError) else "network_error"), None
    except TimeoutError:
        error, status = "network_timeout", None
    except (UnicodeDecodeError, json.JSONDecodeError):
        error, status = "invalid_response_json", None
    except Exception as exc:
        error, status = "diagnostic_error_" + type(exc).__name__, None
    return None, {"batch": batch_number, "indices": indices, "http_status": status,
                  "latency_ms": round((time.monotonic()-started)*1000),
                  "finish_reason": None, "response_characters": None,
                  "completion_tokens": None, "batch_valid": False, "error": error}


def run(api_key=None):
    key = api_key if api_key is not None else os.environ.get("GONKA_API_KEY", "")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("GONKA_API_KEY is missing")
    script_raw = json.dumps(SCRIPT, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(script_raw).hexdigest()
    all_scenes, reports = [], []
    total = len(SCRIPT["scenes"])
    batches = [list(range(start, min(start+BATCH_SIZE, total))) for start in range(0, total, BATCH_SIZE)]
    for batch_number, indices in enumerate(batches, start=1):
        batch_scenes = [SCRIPT["scenes"][i] for i in indices]
        scenes, report = _post_batch(key, batch_scenes, indices, digest, batch_number)
        reports.append(report)
        if scenes is None:
            break
        all_scenes.extend(scenes)
    final_valid = False
    final_error = None
    if len(all_scenes) == total and len(reports) == len(batches) and all(r["batch_valid"] for r in reports):
        plan = {"schema_version": 1, "source_script_sha256": digest, "scenes": all_scenes}
        try:
            validate_scene_plan(plan, SCRIPT, digest)
            final_valid = True
        except SceneValidationError:
            final_error = "combined_plan_validation_failed"
    elif len(reports) < len(batches):
        final_error = "batch_sequence_stopped_after_failure"
    else:
        final_error = "one_or_more_batches_failed"
    return {
        "diagnostic": "minimax_batched_scene_diagnostic",
        "model": MODEL,
        "batch_policy": "sequential_batches_of_at_most_two_scenes_no_retries",
        "request_count": len(reports),
        "planned_batch_count": len(batches),
        "batch_max_completion_tokens": BATCH_MAX_TOKENS,
        "total_completion_token_allowance": BATCH_MAX_TOKENS * len(batches),
        "batches": reports,
        "combined_scene_count": len(all_scenes),
        "combined_plan_valid": final_valid,
        "approved_script_binding_valid": final_valid,
        "error": final_error,
    }


def main():
    try:
        report = run()
    except ValueError:
        print(json.dumps({"diagnostic": "minimax_batched_scene_diagnostic",
                          "completed": False, "error": "configuration_error"}))
        return 2
    report["completed"] = True
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
