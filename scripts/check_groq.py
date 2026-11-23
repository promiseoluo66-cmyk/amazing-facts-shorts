"""Run a safe, non-production Groq model-access and image-input diagnostic."""
import base64
import json
import os
import subprocess
import sys
import tempfile

import clip_judge

# A small, locally embedded PNG with a red circle, blue square and green triangle.
# This tests whether the configured model endpoint accepts image input; it does not
# measure wildlife recognition accuracy.
PROBE_PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAQAAAAEACAIAAADTED8xAAAEAElEQVR42u3dMVLjSgBFUcmlfTggcsA6WASrI2BFBI4IWEmTkkA5QLake078q4aS3u0WwZ+ZxxgTVJ08AgQAAgABgABAACAAEAAIAAQAAgABgABAACAAEAAIAAQAAgABgABAACAA2JZlpz/35+Vyy3/2dL16x/xh3stfjHXj4vXAoQL4l90rgf0FsNL0ZcCmA7jD7vdewvn1w3Cnafp6fz7UL8EPmf7PP9qFEHSy/k39DNzZYnauAjeA9bsKBGBnGvAJZF4+h9wA1u8qEIA9aUAAlqQBAdiQBgRgPRoQAAggfXC6BARQX4wGBFDfigYEAAIIH5MuAQHU96EBAYAAwkejS0AAIAAQQPOrwFeQAEAA4ePQJSAAEACUAyh/CfgKEgAIAAQAAoBSAH4L9ATcACAAEAAIAAQAAgABgABAACAAEAAIAHYfgH9P1xNwA4AAQAAgACgFUP4t0G/AAgABQDmA5peA7x8BgACSx6HjXwAgABBA7avA948AQADJo9HxL4DuPqxfACCA5DHp+BdAdyvWL4DuYqxfACCA5MHp+BdAdz3WL4DuhqxfAN0lWb8Aunuy/mNbHriqjf/DuqbvBuguzPoF0N2Z9fsEin4Omb4boLs863cDRK8C0xfA5r6/71CC3bNs9idb9UIwfbYewBoXgt2zswB+2+6NPVg8BwnAslmD/yEGAYAAQADQMo8xPAXcACAAEAAIAAQAAgABgABAACAAEAAIAAQAAgABgABAACAAEAAIAAQAAgABgABAACAAEAAIAARQcn578RAEkF6/BgRQP/s1IAAQQPjT3yUggPovvhoQQHf9GhAACCB8/LsEBFBfvwYEUF+/BgRQX78GBAACCB//LgEB1NevAQHU168BAdTXrwEBgADCx79LQAD19WtAAPX1a0AAIIDw8e8SEEB9/RoQQH39GhBAff0aEAAIIHz8uwQEUF+/BgRgeRoQAAggfui6BARQX5sGBFDfmQYEUF+YBgQAAggfri4BAdRXpQEB1PekAQGAAMJHqUtAAPUNaUAA9fVoQAD13WhAACCA8JHpEhBAfSsaEEB9JRoQQH0fGhAACCB8NLoEBFDfhAYEUF+DBgSAABz/4YPQJXCyfk9AAN69BgTgrWtAACAAB55nIgBv2pMRgHfs+QgABOB485QE4L16VgLwRj0xAXiXnpsAQACOMU9PAN6fZygAb86TFAAIwKHleQrA2/JUBeA9ebYC8IY8YQGAABxOnrMAvBVPWwDeh2cuAG/CkxcACMDx7/kLwPq9BQFYv3chABCA498bEYD1ey9rmscY3hw+gUAAIAAQAAgABAACAAGAAEAAIAAQAAgABAACAAGAAEAAIAAQAAgABAAb8g0FlVHgAdMElAAAAABJRU5ErkJggg=="
)


def fail(message):
    print("GROQ_DIAGNOSTIC_FAILED: " + message)
    sys.exit(1)


def curl_json(url, payload=None, use_app_user_agent=True):
    """Compare curl transport without exposing the bearer token in command arguments."""
    with tempfile.TemporaryDirectory() as directory:
        header_path = os.path.join(directory, "headers.txt")
        body_path = os.path.join(directory, "body.txt")
        command = [
            "curl", "--config", "-", "--silent", "--show-error",
            "--connect-timeout", "15", "--max-time", "90",
            "--dump-header", header_path, "--output", body_path,
            "--write-out", "%{http_code}\\t%{time_total}",
        ]
        config = [
            'header = "Authorization: Bearer ' + client.key.replace("\\\\", "\\\\\\\\").replace('"', '\\\\"') + '"',
            'header = "Accept: application/json"',
        ]
        if use_app_user_agent:
            config.append('user-agent = "amazing-facts-shorts-groq-diagnostic/1.0"')
        if payload is not None:
            payload_path = os.path.join(directory, "request.json")
            with open(payload_path, "w", encoding="utf-8") as handle:
                json.dump(payload, handle)
            command.extend(["--header", "Content-Type: application/json",
                            "--data-binary", "@" + payload_path])
        command.append(url)
        result = subprocess.run(command, input="\\n".join(config) + "\\n",
                                capture_output=True, text=True, timeout=100)
        parts = result.stdout.strip().split("\\t")
        status = int(parts[0]) if parts and parts[0].isdigit() else 0
        body_text = ""
        try:
            body_text = open(body_path, encoding="utf-8", errors="replace").read()
        except OSError:
            pass
        headers = {}
        try:
            for line in open(header_path, encoding="utf-8", errors="replace"):
                if ":" in line:
                    name, value = line.split(":", 1)
                    if name.lower().strip() in ("content-type", "server", "cf-ray",
                            "cf-cache-status", "x-request-id", "request-id", "date"):
                        headers[name.lower().strip()] = value.strip()[:160]
        except OSError:
            pass
        try:
            response = json.loads(body_text)
        except Exception:
            response = {"_raw_body": body_text[:500]}
        if result.returncode and not status:
            response = {"_curl_error": result.stderr[:300]}
        return status, headers, response


client = clip_judge.GroqJudge()
if not client.key:
    fail("GROQ_API_KEY is missing from GitHub Actions secrets")

# Probe both curl's normal client signature and an explicit app User-Agent.
curl_results = []
for label, app_ua in (("curl_default_user_agent", False),
                      ("curl_descriptive_user_agent", True)):
    code, headers, response = curl_json(clip_judge.GROQ_MODELS, use_app_user_agent=app_ua)
    model_ids = [item.get("id") for item in response.get("data", [])
                 if isinstance(item, dict)] if isinstance(response, dict) else []
    passed = code == 200 and clip_judge.MODEL_ID in model_ids
    curl_results.append((label, app_ua, passed))
    preview = response if code == 200 else response
    print("Groq %s model-list: HTTP %s | headers=%s | response=%s" % (
        label, code, json.dumps(headers, sort_keys=True),
        json.dumps(preview, ensure_ascii=False)[:700]))
    if passed:
        print("GROQ_MODEL_ACCESS_CONFIRMED=true via " + label)

# Compare Python urllib's existing transport against curl from the same runner.
python_model_access = client.check_model_access()
print("GROQ_PYTHON_URLLIB_MODEL_ACCESS=" + str(python_model_access).lower())
if not any(item[2] for item in curl_results) and not python_model_access:
    fail("Neither curl nor Python could list the configured model. HTTP 403 with error 1010 is an edge/browser-signature block; this does not establish an invalid API key or unsupported model. Compare from another network or ask Groq support to inspect the blocked request.")

print("Configured model: " + clip_judge.MODEL_ID)
image_url = "data:image/png;base64," + base64.b64encode(
    base64.b64decode(PROBE_PNG)
).decode("ascii")
messages = [{
    "role": "user",
    "content": [
        {
            "type": "text",
            "text": (
                "Inspect this simple test image. Return JSON only with keys "
                "visible_shapes and dominant_colors. Identify the shapes and their colors."
            ),
        },
        {"type": "image_url", "image_url": {"url": image_url}},
    ],
}]
payload = {
    "model": clip_judge.MODEL_ID,
    "messages": messages,
    "temperature": 0.1,
    "max_tokens": 100,
    "response_format": {"type": "json_object"},
}

# Prefer the curl route that successfully listed the model; otherwise use Python.
successful_curl = next((item for item in curl_results if item[2]), None)
if successful_curl:
    code, headers, response = curl_json(
        clip_judge.GROQ_CHAT, payload, use_app_user_agent=successful_curl[1])
    if code != 200:
        fail("Curl image-input request answered HTTP %s: %s" % (
            code, json.dumps(response, ensure_ascii=False)[:500]))
    try:
        raw_content = response["choices"][0]["message"]["content"]
        parsed = clip_judge.first_json(raw_content, "{")
        if not isinstance(parsed, dict):
            raise ValueError("response JSON is not an object")
    except Exception as exc:
        fail("Curl image request returned unparseable JSON: " + type(exc).__name__)
else:
    raw_content = client._chat(messages, max_tokens=100)
    if raw_content is None:
        fail("Image-input chat request failed: " + (client.note or "no response"))
    try:
        parsed = clip_judge.first_json(raw_content, "{")
        if not isinstance(parsed, dict):
            raise ValueError("response JSON is not an object")
    except Exception as exc:
        fail("Image request returned unparseable JSON: " + type(exc).__name__)

print("GROQ_IMAGE_INPUT_ACCEPTED=true")
print("Probe response parsed as JSON: " + str(parsed))
print("NOTE: This confirms image-input transport only; it does not prove accurate subject recognition.")
