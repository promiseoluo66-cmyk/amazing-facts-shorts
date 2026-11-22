"""Safe live connectivity check for Gemini vision + Pixabay stock video search.

This is deliberately separate from production footage.py:
- one Pixabay search
- up to three temporary preview-image downloads
- one Gemini visual judgement
- one Gemini improved-search generation call
- no production output paths, rendering, Telegram, YouTube, or repository writes
"""
import json
import os
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import clip_judge


PIXABAY_ENDPOINT = "https://pixabay.com/api/videos/"
DEFAULT_QUERY = "honey bee collecting nectar"
TOPIC = "honeybees"
SENTENCE = "A honeybee collects nectar from a flower."
VISUAL = "a honeybee collecting nectar from a flower"


def pixabay_search(api_key, query):
    params = urllib.parse.urlencode({
        "key": api_key,
        "q": query,
        "per_page": 20,
        "safesearch": "true",
    })
    request = urllib.request.Request(
        PIXABAY_ENDPOINT + "?" + params,
        headers={"User-Agent": "AmazingFacts-GeminiPixabay-SmokeTest/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            if response.status != 200:
                raise RuntimeError("Pixabay returned HTTP %s" % response.status)
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError("Pixabay returned HTTP %s" % exc.code) from None
    except urllib.error.URLError as exc:
        raise RuntimeError("Pixabay connection failed (%s)" % type(exc.reason).__name__) from None
    except (ValueError, json.JSONDecodeError):
        raise RuntimeError("Pixabay returned invalid JSON") from None

    hits = payload.get("hits")
    if not isinstance(hits, list):
        raise RuntimeError("Pixabay response did not contain a hits list")
    return hits


def preview_url(hit):
    videos = hit.get("videos") or {}
    for size in ("medium", "small", "large"):
        file_info = videos.get(size) or {}
        if file_info.get("thumbnail"):
            return file_info["thumbnail"]
        if file_info.get("url") and file_info.get("thumbnail"):
            return file_info["thumbnail"]
    picture_id = hit.get("picture_id")
    if picture_id:
        return "https://i.vimeocdn.com/video/%s_640x360.jpg" % picture_id
    return None


def main():
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    pixabay_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    query = os.environ.get("PIXABAY_QUERY", DEFAULT_QUERY).strip() or DEFAULT_QUERY

    if not gemini_key:
        raise RuntimeError("GEMINI_API_KEY is missing")
    if not pixabay_key:
        raise RuntimeError("PIXABAY_API_KEY is missing")

    print("Checking Gemini model access...")
    judge = clip_judge.Gemini()
    if not judge.available:
        raise RuntimeError("Gemini is unavailable: %s" % (judge.note or "no usable model"))
    print("Gemini model access: PASS (%s)" % ", ".join(judge.models[:3]))

    print("Checking Pixabay video search...")
    hits = pixabay_search(pixabay_key, query)
    print("Pixabay search: PASS (HTTP 200; %d result(s))" % len(hits))

    candidates = []
    with tempfile.TemporaryDirectory(prefix="gemini-pixabay-smoke-") as temp_dir:
        for hit in hits:
            if not (4 <= hit.get("duration", 0) <= 40):
                continue
            image_url = preview_url(hit)
            if not image_url:
                continue
            image_path = os.path.join(temp_dir, "preview_%d.jpg" % len(candidates))
            if not clip_judge.fetch_image(image_url, image_path):
                continue
            candidates.append({
                "image": image_path,
                "tags": ", ".join((hit.get("tags") or "").split(",")[:6]),
                "clip_id": str(hit.get("id", "")),
            })
            if len(candidates) >= 3:
                break

        if not candidates:
            raise RuntimeError(
                "Pixabay search worked, but no usable 4–40 second preview images were returned; "
                "Gemini visual judging could not be tested"
            )

        print("Downloaded %d temporary preview image(s)." % len(candidates))
        print("Checking Gemini visual judgement...")
        result = judge.judge(TOPIC, SENTENCE, VISUAL, candidates)
        if not isinstance(result, dict) or not isinstance(result.get("best"), int):
            raise RuntimeError("Gemini did not return a valid visual judgement: %s" % (judge.note or "no response"))
        if not (0 <= result["best"] <= len(candidates)):
            raise RuntimeError("Gemini returned an out-of-range candidate number")

        if result["best"] == 0:
            print("Gemini visual judgement: PASS (it rejected all sample frames, as permitted)")
        else:
            chosen = candidates[result["best"] - 1]
            print("Gemini visual judgement: PASS (selected Pixabay clip ID %s)" % chosen["clip_id"])
        print("Gemini reason: %s" % (result.get("reason") or "No reason supplied"))

        print("Checking Gemini feedback-based search phrase generation...")
        improved = judge.improve_queries(
            "Honeybees collect nectar",
            SENTENCE,
            VISUAL,
            result.get("reason") or "Generate a different stock-footage search angle for the same scene.",
            [query],
        )
        if not improved:
            raise RuntimeError("Gemini returned no improved Pixabay search phrases")
        print("Gemini search improvement: PASS (%s)" % " | ".join(improved))

    print("LIVE SMOKE TEST PASSED")
    print("Verified: Gemini model access, Pixabay search, Gemini visual judgement, Gemini search improvement.")
    print("Not tested: production rendering, Telegram delivery, approval callback, or YouTube upload.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("LIVE SMOKE TEST FAILED: %s" % exc, file=sys.stderr)
        sys.exit(1)
