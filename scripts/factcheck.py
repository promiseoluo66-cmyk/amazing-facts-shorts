"""Compare script sentences with source text using Wekoya DeepSeek.

Failure diagnostics retain structured provider error details after redaction and
describe the request shape without logging prompts or source facts. The caller
must still treat any failed or incomplete check as unverified.
"""
import json
import os
import re
import urllib.error
import urllib.request
import time
from urllib.parse import urlparse

if __package__:
    from scripts.stickman.live_approval import require_live_api_approval
else:
    from stickman.live_approval import require_live_api_approval

URL = "https://wekoya-api.wekoya.tech/v1/chat/completions"
MODEL = "deepseek-v4.1-flash"


def request_attempt_limit():
    """Allow diagnostic runs to make one request while preserving normal retry behavior."""
    try:
        requested = int(os.environ.get("FACTCHECK_MAX_ATTEMPTS", "1"))
    except (TypeError, ValueError):
        requested = 1
    return min(2, max(1, requested))


def get_api_key(environ=None):
    """Read the configured key without accidental surrounding whitespace."""
    source = os.environ if environ is None else environ
    return source.get("WEKOYA_API_KEY", "").strip()


key = get_api_key()
MAX_ERROR_CHARS = 5000
SECRET_PATTERNS = [
    (re.compile(r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s,;]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(\b(?:api[_ -]?key|access[_ -]?token|refresh[_ -]?token|secret|password)\b\s*[:=]\s*)['\"]?[^\s,'\"}]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(wk_(?:live|test)_[A-Za-z0-9_-]+)"), "[REDACTED]"),
    (re.compile(r"(?i)(sk-[A-Za-z0-9_-]{8,})"), "[REDACTED]"),
]


def redact(value):
    """Remove common credential formats before diagnostics are persisted."""
    text = str(value)
    for pattern, replacement in SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text[:MAX_ERROR_CHARS]


def _safe_error_value(value, depth=0):
    """Keep nested provider validation data while dropping credential-like fields."""
    if depth > 6:
        return "[nested detail omitted]"
    if isinstance(value, dict):
        result = {}
        for name, item in list(value.items())[:60]:
            key_name = str(name)
            if re.search(r"(?i)(api.?key|authorization|token|secret|password|cookie)", key_name):
                result[key_name] = "[REDACTED]"
            else:
                result[key_name] = _safe_error_value(item, depth + 1)
        return result
    if isinstance(value, list):
        return [_safe_error_value(item, depth + 1) for item in value[:60]]
    if isinstance(value, str):
        return redact(value)[:2000]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return redact(value)


def safe_execution_error(exc, api_key=""):
    """Explain local request failures without ever persisting the configured key."""
    detail = str(exc)
    if api_key:
        detail = detail.replace(api_key, "[REDACTED]")
    # Also hide the trimmed form if the environment value had surrounding whitespace.
    trimmed_key = api_key.strip() if api_key else ""
    if trimmed_key:
        detail = detail.replace(trimmed_key, "[REDACTED]")
    detail = redact(detail)
    # Collapse control characters so exception text cannot forge diagnostic lines.
    detail = re.sub(r"[\r\n\t]+", " ", detail).strip()
    return "Request execution failed: %s: %s" % (type(exc).__name__, detail[:500])


def safe_error_detail(body):
    """Return detailed structured error data, safely redacted and bounded."""
    if not body:
        return "No response body returned"
    try:
        payload = json.loads(body)
    except (TypeError, ValueError):
        return redact(body.strip()) or "Empty response body"
    if isinstance(payload, dict):
        error = payload.get("error", payload)
    else:
        error = payload
    safe = _safe_error_value(error)
    try:
        detail = json.dumps(safe, ensure_ascii=False, sort_keys=True)
    except (TypeError, ValueError):
        detail = redact(safe)
    return detail[:MAX_ERROR_CHARS] or "Provider returned an empty error object"


def request_shape_metadata(payload):
    """Describe the JSON request structure, never its prompt or source content."""
    null_fields = []

    def find_nulls(value, path="$", depth=0):
        if depth > 8:
            return
        if value is None:
            null_fields.append(path)
        elif isinstance(value, dict):
            for name, child in value.items():
                find_nulls(child, "%s.%s" % (path, name), depth + 1)
        elif isinstance(value, list):
            for index, child in enumerate(value[:100]):
                find_nulls(child, "%s[%d]" % (path, index), depth + 1)

    find_nulls(payload)
    messages = payload.get("messages") if isinstance(payload, dict) else None
    message_info = []
    if isinstance(messages, list):
        for index, message in enumerate(messages[:30]):
            if not isinstance(message, dict):
                message_info.append({"index": index, "message_type": type(message).__name__})
                continue
            content = message.get("content")
            info = {
                "index": index,
                "role": message.get("role"),
                "role_type": type(message.get("role")).__name__,
                "content_type": type(content).__name__,
                "content_is_null": content is None,
            }
            if isinstance(content, str):
                info["content_length"] = len(content)
                info["content_is_empty"] = not content.strip()
            elif isinstance(content, list):
                info["content_item_types"] = [type(part).__name__ for part in content[:20]]
            message_info.append(info)
    return {
        "payload_fields": list(payload.keys()) if isinstance(payload, dict) else [],
        "payload_field_types": {name: type(value).__name__ for name, value in payload.items()}
                               if isinstance(payload, dict) else {},
        "model": payload.get("model") if isinstance(payload, dict) else None,
        "max_tokens": payload.get("max_tokens") if isinstance(payload, dict) else None,
        "messages_count": len(messages) if isinstance(messages, list) else None,
        "messages": message_info,
        "null_fields": null_fields,
    }


def safe_response_headers(raw_headers):
    """Return an allowlist only; cookies and arbitrary headers are never retained."""
    allowed = {"content-type", "x-request-id", "request-id", "x-trace-id", "traceparent"}
    result = {}
    for line in raw_headers.splitlines():
        if ":" not in line:
            continue
        name, value = line.split(":", 1)
        key_name = name.strip().lower()
        if key_name in allowed:
            result[key_name] = redact(value.strip())
    return result


def diagnostic_record(status, body, raw_headers, transport_detail=None,
                      request_duration_ms=None, request_payload=None):
    payload = request_payload or {
        "model": MODEL, "max_tokens": 2500,
        "messages": [{"role": "system", "content": ""}, {"role": "user", "content": ""}],
    }
    record = {
        "http_status": status or None,
        "request_duration_ms": request_duration_ms,
        "endpoint_host": urlparse(URL).hostname,
        "model": MODEL,
        "request_metadata": request_shape_metadata(payload),
        "response_headers": safe_response_headers(raw_headers),
        "provider_error": safe_error_detail(body),
    }
    if transport_detail:
        record["transport_error"] = redact(transport_detail)
    return record


def response_contains_error(body):
    """Bridge may encode an error object in a successful HTTP status."""
    try:
        payload = json.loads(body)
    except (TypeError, ValueError):
        return False
    return isinstance(payload, dict) and isinstance(payload.get("error"), (dict, str))


def save(obj):
    with open("output/factcheck.json", "w") as handle:
        json.dump(obj, handle, indent=2, ensure_ascii=False)
    print(json.dumps(obj, indent=2, ensure_ascii=False)[:8000])


def sentences_of(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def parse_items(content):
    start = content.find("[")
    if start < 0:
        raise ValueError("No JSON array found")
    obj, _ = json.JSONDecoder().raw_decode(content[start:])
    return obj


def main():
    try:
        with open("output/script.json") as handle:
            script = json.load(handle)
    except Exception:
        save({"ran": False, "reason": "No script found"})
        return
    sents = sentences_of(script.get("narration", ""))
    facts_path = "output/facts.txt"
    if os.path.exists(facts_path):
        with open(facts_path, encoding="utf-8") as handle:
            facts = handle.read().strip()
    else:
        facts = ""
    if not facts:
        save({"ran": False, "reason": "No source text was given for this video, so nothing could be checked. Treat every claim as unverified."})
        return
    if not key:
        save({"ran": False, "reason": "WEKOYA_API_KEY missing, fact-check skipped"})
        return
    numbered = "\n".join("%d. %s" % (i + 1, s) for i, s in enumerate(sents))
    system = ("You are a strict fact-checker. You get SOURCE TEXT and numbered SENTENCES from a video script. "
              "For each sentence decide whether the source text supports it. Judge only against the source text, "
              "not your own knowledge. Verdicts: supported, partly, unsupported, no_claim. Be strict about wording. "
              "Output only a JSON array in order: {\"n\": number, \"verdict\": one of the four, \"note\": under 15 words}.")
    user = "SOURCE TEXT:\n%s\n\nSENTENCES:\n%s" % (facts[:12000], numbered)
    payload = {"model": MODEL, "max_tokens": 8000, "messages": [
        {"role": "system", "content": system}, {"role": "user", "content": user}]}
    request_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    status, body, headers, transport_error = "", "", "", None
    # Fail closed immediately before the first possible provider request.
    require_live_api_approval()
    started = time.monotonic()
    max_attempts = request_attempt_limit()
    for attempt in range(max_attempts):
        request = urllib.request.Request(
            URL,
            data=request_bytes,
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                status = str(response.status)
                body = response.read(65537).decode("utf-8", errors="replace")
                headers = str(response.headers)
            if status == "200":
                break
        except urllib.error.HTTPError as exc:
            status = str(exc.code)
            body = exc.read(65537).decode("utf-8", errors="replace")
            headers = str(exc.headers)
            if exc.code not in (408, 409, 425, 429, 500, 502, 503, 504):
                break
        except (urllib.error.URLError, TimeoutError) as exc:
            transport_error = "Network error: " + type(exc).__name__
            break
        except Exception as exc:
            transport_error = safe_execution_error(exc, key)
            break
        if attempt < max_attempts - 1:
            time.sleep(10)
    provider_error = response_contains_error(body)
    if status != "200" or provider_error:
        diagnostic = diagnostic_record(status, body, headers, transport_error,
                                      int((time.monotonic() - started) * 1000), payload)
        save({"ran": False, "reason": "Fact-check request failed; claims remain unverified",
              "diagnostics": diagnostic})
        return
    try:
        content = json.loads(body)["choices"][0]["message"]["content"]
        items = parse_items(content)
        by_n = {int(i["n"]): i for i in items}
        out = []
        for n, sentence in enumerate(sents, 1):
            item = by_n.get(n, {})
            out.append({"n": n, "sentence": sentence, "verdict": item.get("verdict", "unchecked"), "note": item.get("note", "")})
        flagged = [item for item in out if item["verdict"] not in ("supported", "no_claim")]
        ok = sum(1 for item in out if item["verdict"] == "supported")
        save({"ran": True, "supported": ok, "total": len(out), "flagged": len(flagged), "items": out})
        if flagged:
            print("FACT-CHECK REVIEW REQUIRED: %d sentence(s) are not fully supported." % len(flagged))
    except Exception as exc:
        save({"ran": False, "reason": "Could not read the fact-check answer (%s)" % type(exc).__name__})


if __name__ == "__main__":
    main()
