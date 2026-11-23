"""Run a safe, non-production Groq model-access and image-input diagnostic."""
import base64
import os
import sys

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


client = clip_judge.GroqJudge()
if not client.key:
    fail("GROQ_API_KEY is missing from GitHub Actions secrets")

if not client.check_model_access():
    fail(client.note)

print("GROQ_MODEL_ACCESS_CONFIRMED=true")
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
response = client._chat(messages, max_tokens=100)
if response is None:
    fail("Image-input chat request failed: " + (client.note or "no response"))

try:
    parsed = clip_judge.first_json(response, "{")
    if not isinstance(parsed, dict):
        raise ValueError("response JSON is not an object")
except Exception as exc:
    fail("Image request returned unparseable JSON: " + type(exc).__name__)

print("GROQ_IMAGE_INPUT_ACCEPTED=true")
print("Probe response parsed as JSON: " + str(parsed))
print("NOTE: This confirms image-input transport only; it does not prove accurate subject recognition.")
