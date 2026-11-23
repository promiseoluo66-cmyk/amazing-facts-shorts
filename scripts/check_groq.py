"""Run a safe, non-production Groq model-access and image-input diagnostic."""
import base64
import json
import os
import subprocess
import sys
import tempfile
import urllib.request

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
            "--write-out", "%{http_code}",
        ]
        config = [
            "header = " + json.dumps("Authorization: Bearer " + client.key),
            "header = " + json.dumps("Accept: application/json"),
        ]
        if use_app_user_agent:
            config.append("user-agent = " + json.dumps("amazing-facts-shorts-groq-diagnostic/1.0"))
        if payload is not None:
            payload_path = os.path.join(directory, "request.json")
            with open(payload_path, "w", encoding="utf-8") as handle:
                json.dump(payload, handle)
            command.extend(["--header", "Content-Type: application/json",
                            "--data-binary", "@" + payload_path])
        command.append(url)
        result = subprocess.run(command, input="\n".join(config) + "\n",
                                capture_output=True, text=True, timeout=100)
        status_text = result.stdout.strip()
        status = int(status_text) if status_text.isdigit() else 0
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

# Real-world, licensed visual-identity evaluation. These images are downloaded
# temporarily in the Actions runner and are not committed to the repository.
# Positive: Ruby-Throated Hummingbird in flight, Gareth Rasberry, CC BY-SA 3.0.
# https://commons.wikimedia.org/wiki/File:Ruby-Throated_Hummingbird_in_flight.jpg
# Negative: Hemaris thysbe (hummingbird clearwing moth), Jacy Lucier, CC BY-SA 4.0.
# https://commons.wikimedia.org/wiki/File:Hemaris_thysbe_1.jpg
TEST_IMAGES = {
    "real_hummingbird": (
        "https://upload.wikimedia.org/wikipedia/commons/c/c2/Ruby-Throated_Hummingbird_in_flight.jpg",
        "hummingbird, ruby-throated hummingbird, bird, flying",
    ),
    "hummingbird_hawk_moth": (
        "https://upload.wikimedia.org/wikipedia/commons/6/63/Hemaris_thysbe_1.jpg",
        "hummingbird, hummingbird hawk moth, insect, moth, hovering",
    ),
}


def download_test_image(url, destination):
    request = urllib.request.Request(url, headers={
        "User-Agent": "AmazingFactsShorts-GroqVisualEval/1.0 (+https://github.com/promiseoluo66-cmyk/amazing-facts-shorts)",
        "Accept": "image/jpeg",
    })
    with urllib.request.urlopen(request, timeout=45) as response:
        content_type = response.headers.get("Content-Type", "").lower()
        data = response.read(8 * 1024 * 1024 + 1)
    if not content_type.startswith("image/jpeg"):
        raise ValueError("test asset did not return JPEG content")
    if len(data) < 2000 or len(data) > 8 * 1024 * 1024:
        raise ValueError("test asset size was outside the expected range")
    with open(destination, "wb") as handle:
        handle.write(data)


with tempfile.TemporaryDirectory() as temp_dir:
    paths = {}
    for name, (url, tags) in TEST_IMAGES.items():
        image_path = os.path.join(temp_dir, name + ".jpg")
        download_test_image(url, image_path)
        paths[name] = {"image": image_path, "tags": tags}
        print("VISUAL_EVAL_ASSET_READY=" + name)

    judge = clip_judge.GroqJudge()
    if not judge.check_model_access():
        fail("Groq model access failed before visual identity evaluation: " + judge.note)

    topic = "hummingbird"
    sentence = "A real hummingbird hovers in flight."
    visual = "hummingbird bird flying"

    positive = judge.judge(topic, sentence, visual, [paths["real_hummingbird"]])
    print("VISUAL_EVAL_POSITIVE=" + json.dumps(positive, ensure_ascii=False))
    negative = judge.judge(topic, sentence, visual, [paths["hummingbird_hawk_moth"]])
    print("VISUAL_EVAL_LOOKALIKE_ONLY=" + json.dumps(negative, ensure_ascii=False))
    comparison = judge.judge(
        topic, sentence, visual,
        [paths["hummingbird_hawk_moth"], paths["real_hummingbird"]],
    )
    print("VISUAL_EVAL_HEAD_TO_HEAD=" + json.dumps(comparison, ensure_ascii=False))

    results_ok = (
        isinstance(positive, dict) and positive.get("best") == 1
        and isinstance(negative, dict) and negative.get("best") == 0
        and isinstance(comparison, dict) and comparison.get("best") == 2
    )
    if not results_ok:
        fail(
            "Visual identity test did not meet every expected result. "
            "Expected positive=1, moth-only=0, head-to-head=2. "
            "Do not enable automatic clip selection on this evidence."
        )

print("GROQ_VISUAL_IDENTITY_EVAL_PASS=true")
print("Expected: accept real hummingbird, reject moth-only, choose hummingbird over moth.")
