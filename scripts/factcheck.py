"""Compare script sentences with source text using Wekoya DeepSeek.

Failure diagnostics retain provider error details after redaction. The caller must
still treat any failed or incomplete check as unverified.
"""
import json
import os
import re
import subprocess
import time
from urllib.parse import urlparse

URL = "https://wekoya-api.wekoya.tech/v1/chat/completions"
MODEL = "deepseek-v4.1-flash"

def request_attempt_limit():
    """Allow diagnostic runs to make one request while preserving normal retry behavior."""
    try:
        requested = int(os.environ.get("FACTCHECK_MAX_ATTEMPTS", "5"))
    except (TypeError, ValueError):
        requested = 5
    return min(5, max(1, requested))


key = os.environ.get("WEKOYA_API_KEY", "")
MAX_ERROR_CHARS = 1200
SECRET_PATTERNS = [
    (re.compile(r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s,;]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(\b(?:api[_ -]?key|access[_ -]?token|refresh[_ -]?token|secret|password)\b\s*[:=]\s*)['\"]?[^\s,'\"}]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(sk-[A-Za-z0-9_-]{8,})"), "[REDACTED]"),
]


def redact(value):
    """Remove common credential formats before diagnostics are persisted."""
    text = str(value)
    for pattern, replacement in SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text[:MAX_ERROR_CHARS]


def safe_error_detail(body):
    """Extract only provider error fields; never persist an arbitrary JSON body."""
    if not body:
        return "No response body returned"
    try:
        payload = json.loads(body)
    except (TypeError, ValueError):
        return redact(body.strip()) or "Empty response body"
    if not isinstance(payload, dict):
        return redact(body.strip())
    error = payload.get("error", payload)
    if isinstance(error, dict):
        parts = []
        for name in ("type", "code", "message", "param", "detail"):
            value = error.get(name)
            if value is not None and not isinstance(value, (dict, list)):
                parts.append("%s=%s" % (name, redact(value)))
        return "; ".join(parts)[:MAX_ERROR_CHARS] or "JSON error response contained no standard error fields"
    if isinstance(error, (str, int, float)):
        return redact(error)
    return "JSON error response contained an unrecognised error format"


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


def diagnostic_record(status, body, raw_headers, stderr, curl_error=None, request_duration_ms=None):
    record = {
        "http_status": status or None,
        "request_duration_ms": request_duration_ms,
        "endpoint_host": urlparse(URL).hostname,
        "model": MODEL,
        "request_metadata": {
            "payload_fields": ["model", "max_tokens", "messages"],
            "max_tokens": 8000,
            "message_roles": ["system", "user"],
        },
        "response_headers": safe_response_headers(raw_headers),
        "provider_error": safe_error_detail(body),
    }
    if curl_error:
        record["transport_error"] = redact(curl_error)
    elif stderr.strip():
        record["curl_stderr"] = redact(stderr.strip())
    return record


def save(obj):
    with open("output/factcheck.json", "w") as handle:
        json.dump(obj, handle, indent=2, ensure_ascii=False)
    print(json.dumps(obj, indent=2, ensure_ascii=False)[:2500])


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
    facts = open("output/facts.txt").read().strip() if os.path.exists("output/facts.txt") else ""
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
    with open("fc-body.json", "w") as handle:
        json.dump(payload, handle)
    status, body, headers, stderr, transport_error = "", "", "", "", None
    started = time.monotonic()
    max_attempts = request_attempt_limit()
    for attempt in range(max_attempts):
        try:
            result = subprocess.run(
                ["curl", "-sS", "-m", "180", "-D", "fc-headers.txt", "-o", "fc-resp.json",
                 "-w", "%{http_code}", "-X", "POST", URL,
                 "-H", "Authorization: Bearer " + key, "-H", "Content-Type: application/json",
                 "-H", "Accept: application/json", "-d", "@fc-body.json"],
                capture_output=True, text=True, check=False)
            status, stderr = result.stdout.strip(), result.stderr
            body = open("fc-resp.json").read() if os.path.exists("fc-resp.json") else ""
            headers = open("fc-headers.txt").read() if os.path.exists("fc-headers.txt") else ""
            if status == "200":
                break
            if not status:
                transport_error = "curl exited with code %s" % result.returncode
                break
        except Exception as exc:
            transport_error = "Request execution failed: %s" % type(exc).__name__
            break
        if attempt < max_attempts - 1:
            time.sleep(20)
    if status != "200":
        diagnostic = diagnostic_record(status, body, headers, stderr, transport_error, int((time.monotonic() - started) * 1000))
        save({"ran": False, "reason": "Fact-check request failed; claims remain unverified", "diagnostics": diagnostic})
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
