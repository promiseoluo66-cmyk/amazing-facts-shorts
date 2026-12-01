"""One-request, MiniMax-only diagnostic for scene-plan output completion.

Never logs credentials or raw model output. Does not touch production artifacts.
"""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from scripts.stickman.model_test import API_URL, MAX_RESPONSE_BYTES
from scripts.stickman.scene_benchmark import SCRIPT, _extract_content, _score, _usage
from scripts.stickman.validate import validate_scene_plan, SceneValidationError

MODEL = "MiniMaxAI/MiniMax-M2.7"
MAX_TOKENS = 5000
TIMEOUT_SECONDS = 90


def run(api_key=None):
    key = api_key if api_key is not None else os.environ.get("GONKA_API_KEY", "")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("GONKA_API_KEY is missing")

    raw_script = json.dumps(SCRIPT, ensure_ascii=False, separators=(",", ":")).encode()
    digest = hashlib.sha256(raw_script).hexdigest()
    schema = json.loads(Path("scripts/stickman/scene.schema.json").read_text(encoding="utf-8"))

    system = (
        "Create a visual-only stickman scene plan. Return exactly one JSON object, no markdown. "
        "Follow the JSON Schema exactly; no extra keys. Produce exactly 7 scenes, in order, "
        "with script_scene_index 0 through 6. Use only allowed enum values. Keep each scene "
        "simple: usually 1-2 props, 0-1 character, and only necessary connectors. "
        "Do not write narration, captions, facts, or text. Do not change the approved script. "
        "Copy source_script_sha256 exactly."
    )
    user = json.dumps({
        "schema": schema,
        "approved_script": SCRIPT,
        "source_script_sha256": digest,
        "output_requirements": {
            "schema_version": 1,
            "source_script_sha256": digest,
            "scenes": "exactly seven objects conforming to schema"
        }
    }, ensure_ascii=False, separators=(",", ":"))

    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": 0,
        "max_tokens": MAX_TOKENS
    }, separators=(",", ":")).encode()
    request = urllib.request.Request(API_URL, data=body, headers={
        "Authorization": "Bearer " + key.strip(),
        "Content-Type": "application/json",
        "Accept": "application/json"
    }, method="POST")

    started = time.monotonic()
    status = None
    error = None
    usage = None
    finish_reason = None
    content_length = None
    json_parse_valid = False
    ends_with_closing_brace = False
    schema_valid = False
    script_binding_valid = False
    metrics = None
    validation_error = None

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status = int(response.status)
            raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            error = "response_too_large"
        else:
            envelope = json.loads(raw.decode("utf-8"))
            if not isinstance(envelope, dict):
                error = "invalid_response_envelope"
            else:
                usage = _usage(envelope)
                choices = envelope.get("choices")
                if isinstance(choices, list) and choices and isinstance(choices[0], dict):
                    finish_reason = choices[0].get("finish_reason")
                content = _extract_content(envelope)
                if content is None:
                    error = "missing_model_content"
                else:
                    content_length = len(content)
                    ends_with_closing_brace = content.rstrip().endswith("}")
                    try:
                        plan = json.loads(content)
                        json_parse_valid = isinstance(plan, dict)
                        if not json_parse_valid:
                            error = "json_root_not_object"
                        else:
                            try:
                                validate_scene_plan(plan, SCRIPT, digest)
                                schema_valid = True
                                script_binding_valid = plan.get("source_script_sha256") == digest
                                metrics = _score(plan)
                            except SceneValidationError as exc:
                                validation_error = type(exc).__name__
                                error = "scene_plan_validation_failed"
                            except (ValueError, TypeError, KeyError) as exc:
                                validation_error = type(exc).__name__
                                error = "scene_plan_validation_failed"
                    except json.JSONDecodeError as exc:
                        error = "json_incomplete_or_invalid"
                        validation_error = "unexpected_end" if "Unterminated" in exc.msg or "Expecting" in exc.msg else "invalid_json"
    except urllib.error.HTTPError as exc:
        status, error = int(exc.code), "http_error"
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", None)
        error = "network_timeout" if isinstance(reason, TimeoutError) else "network_error"
    except TimeoutError:
        error = "network_timeout"
    except (UnicodeDecodeError, json.JSONDecodeError):
        error = "invalid_response_json"
    except Exception as exc:
        error = "diagnostic_error_" + type(exc).__name__

    result = {
        "model": MODEL,
        "http_status": status,
        "accepted": status is not None and 200 <= status < 300,
        "latency_ms": round((time.monotonic() - started) * 1000),
        "max_completion_tokens": MAX_TOKENS,
        "timeout_seconds": TIMEOUT_SECONDS,
        "completion_finish_reason": finish_reason if isinstance(finish_reason, str) else None,
        "response_characters": content_length,
        "ends_with_closing_brace": ends_with_closing_brace,
        "json_parse_valid": json_parse_valid,
        "schema_valid": schema_valid,
        "approved_script_binding_valid": script_binding_valid,
        "metrics": metrics,
        "usage": usage,
        "safe_validation_error": validation_error,
        "error": error
    }
    return result


def main():
    try:
        result = run()
    except ValueError:
        print(json.dumps({"diagnostic": "minimax_scene_output_diagnostic", "completed": False, "error": "configuration_error"}))
        return 2
    print(json.dumps({"diagnostic": "minimax_scene_output_diagnostic", "completed": True, "request_policy": "exactly_one_minimax_request_no_retries", "result": result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
