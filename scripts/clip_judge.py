"""Gemini judges stock-footage previews and writes improved Pixabay searches.
Gemini's visual rejection reason is fed back to Gemini to create better search phrases.
The current visual check uses one Pixabay preview image per candidate, not full-motion video.
If Gemini is unavailable, the caller must stop rather than use unchecked footage."""
import base64
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request

GEMINI = "https://generativelanguage.googleapis.com/v1beta"
MAX_GEMINI_CALLS = 24      # per video; keep free-tier usage bounded
MAX_MODELS_PER_REQUEST = 2
RATE_LIMIT_WAIT_SECONDS = 30


def http_json(url, payload=None, headers=None, timeout=120):
    data = json.dumps(payload).encode() if payload is not None else None
    h = dict(headers or {})
    if payload is not None:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.load(e)
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"error": type(e).__name__}


def first_json(content, opener):
    obj, _ = json.JSONDecoder().raw_decode(content[content.find(opener):])
    return obj


def rank_models(names):
    def ver(n, tail):
        m = re.fullmatch(r"gemini-(\d+(?:\.\d+)?)-" + tail, n)
        return float(m.group(1)) if m else None
    stable = sorted([n for n in names if ver(n, "flash") is not None], key=lambda n: ver(n, "flash"), reverse=True)
    lite = sorted([n for n in names if ver(n, "flash-lite") is not None], key=lambda n: ver(n, "flash-lite"), reverse=True)
    latest = [n for n in names if n == "gemini-flash-latest"]
    # Try lighter Flash-Lite models first; keep regular Flash as backup.
    # Names are discovered from the API, so unavailable models are never hard-coded.
    chosen = lite[:1] + stable[:2] + lite[1:2] + latest
    if not chosen:
        chosen = [n for n in names if "flash" in n and not any(x in n for x in ("image", "tts", "live", "audio", "embedding", "exp"))][:3]
    return chosen


def fetch_image(url, path):
    r = subprocess.run(["curl", "-fsSL", "-m", "30", "-o", path, url], capture_output=True, text=True)
    return r.returncode == 0 and os.path.exists(path) and os.path.getsize(path) > 2000


class Gemini:
    def __init__(self):
        self.key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.models = []
        self.calls = 0
        self.failures = 0
        self.note = ""
        self.used_model = ""
        if not self.key:
            self.note = "no GEMINI_API_KEY"
            return
        code, resp = http_json(GEMINI + "/models?pageSize=200", headers={"x-goog-api-key": self.key}, timeout=60)
        if code != 200:
            self.note = "model list answered HTTP %s" % code
            return
        names = [m["name"].split("/")[-1] for m in resp.get("models", [])
                 if "generateContent" in m.get("supportedGenerationMethods", [])]
        self.models = rank_models(names)
        if not self.models:
            self.note = "no usable Gemini model"

    @property
    def available(self):
        return bool(self.models) and self.failures < 3 and self.calls < MAX_GEMINI_CALLS

    def judge(self, topic, sentence, visual, candidates):
        """candidates: list of dicts with 'image' (path to a preview jpg) and 'tags'.
        Returns {'best': 0..N, 'reason': str} (0 means none fits), or None if Gemini could not answer."""
        if not self.available or not candidates:
            return None
        parts = [{"text": (
            "You choose stock footage for one scene of a vertical YouTube Short about: %s.\n"
            "The sentence spoken during the scene: %s\nThe intended shot: %s\n"
            "Below are %d candidate clips, each shown by one preview frame and its first tags. Pick the one whose picture best "
            "illustrates the sentence and clearly shows the topic as real footage. Answer 0 (none fits) when no candidate shows the "
            "topic or fits the sentence: for example it shows a different subject, a cartoon or render, a logo or text, or food "
            "when the topic is not food. Judge the picture, not the tags. Reply with JSON only: "
            "{\"best\": a number from 0 to %d, \"reason\": \"under 15 words; if best is 0, say what the frames showed instead of what is needed\"}"
            % (topic, sentence, visual, len(candidates), len(candidates)))}]
        for k, c in enumerate(candidates, 1):
            parts.append({"text": "Candidate %d (tags: %s):" % (k, c.get("tags", ""))})
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(open(c["image"], "rb").read()).decode()}})
        body = {"contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1}}
        # Try the best available Flash-Lite model first, then regular Flash as backup.
        models_to_try = self.models[:MAX_MODELS_PER_REQUEST]
        rate_limited = False
        for model in models_to_try:
            for attempt in range(2):
                self.calls += 1
                code, resp = http_json("%s/models/%s:generateContent" % (GEMINI, model), body,
                                       {"x-goog-api-key": self.key}, 120)
                if code == 200:
                    try:
                        result = first_json(resp["candidates"][0]["content"]["parts"][0]["text"], "{")
                        best = int(result.get("best", 0))
                        self.used_model = model
                        self.failures = 0
                        return {"best": best if 0 <= best <= len(candidates) else 0, "reason": str(result.get("reason", ""))}
                    except Exception:
                        break
                if code == 429:
                    if attempt == 0:
                        print("Gemini rate limit (HTTP 429); waiting %ss before one retry" % RATE_LIMIT_WAIT_SECONDS)
                        time.sleep(RATE_LIMIT_WAIT_SECONDS)
                        continue
                    rate_limited = True
                    break
                if code in (0, 500, 502, 503, 504) and attempt == 0:
                    delay = 20 if code in (0, 503, 504) else 10
                    print("Gemini model %s returned HTTP %s; retrying in %ss" % (model, code, delay))
                    time.sleep(delay)
                    continue
                break
            if rate_limited:
                break
        self.failures += 1
        self.note = "Gemini did not answer (models tried: %s; last HTTP %s%s)" % (", ".join(models_to_try), code, "; rate limit persisted after waiting" if rate_limited else "")
        return None

    def improve_queries(self, topic, sentence, visual, reason, tried):
        """Use Gemini's own visual rejection feedback to create up to 3 new Pixabay searches."""
        if not self.available:
            raise RuntimeError("Gemini is unavailable for improved searches: %s" % (self.note or "call limit reached"))

        prompt = (
            "You are improving Pixabay STOCK VIDEO search phrases for one scene in a YouTube Short.\n"
            "Topic: %s\nScene narration: %s\nIntended visual: %s\n"
            "Your previous visual inspection rejected the candidates for this reason: %s\n"
            "Search phrases already tried: %s\n\n"
            "Infer what was wrong with the rejected visuals and correct the search strategy. "
            "Suggest 3 genuinely different, concrete, filmable Pixabay search phrases, each 1 to 4 words. "
            "Prefer real-world subjects and actions that a stock-video library is likely to contain. "
            "Keep the actual topic or a close visual synonym where useful. Do not repeat any tried phrase. "
            "Do not output YouTube hashtags; these are Pixabay search terms. "
            "Return ONLY a JSON array containing exactly 3 strings."
        ) % (topic, sentence, visual, reason, ", ".join(tried))
        body = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
        last_code = 0
        last_problem = "no usable response"
        models_to_try = self.models[:MAX_MODELS_PER_REQUEST]
        retryable_codes = {0, 408, 429, 500, 502, 503, 504}
        rate_limited = False
        for model in models_to_try:
            # Reserve one call so Gemini can judge the clips found by this improved search.
            for attempt in range(2):
                if self.calls >= MAX_GEMINI_CALLS - 1:
                    break
                self.calls += 1
                last_code, resp = http_json(
                    "%s/models/%s:generateContent" % (GEMINI, model),
                    body, {"x-goog-api-key": self.key}, 90
                )
                if last_code != 200:
                    last_problem = "HTTP %s" % last_code
                    if last_code in retryable_codes and attempt == 0:
                        # A short retry helps with transient service overload without
                        # spending the full per-video Gemini budget on one model.
                        delay = RATE_LIMIT_WAIT_SECONDS if last_code == 429 else (20 if last_code in (0, 503, 504) else 10)
                        print(
                            "Gemini search model %s returned %s; retrying once in %ss"
                            % (model, last_code, delay)
                        )
                        time.sleep(delay)
                        continue
                    if last_code == 429:
                        rate_limited = True
                        break
                    break

                try:
                    items = first_json(resp["candidates"][0]["content"]["parts"][0]["text"], "[")
                    if not isinstance(items, list):
                        last_problem = "Gemini returned a non-list search response"
                        break
                    tried_lower = {str(t).strip().casefold() for t in tried}
                    out = []
                    for item in items:
                        phrase = re.sub(r"[^a-zA-Z0-9\s-]", " ", str(item)).strip()
                        phrase = re.sub(r"\s+", " ", phrase)
                        if not phrase or phrase.casefold() in tried_lower or phrase.casefold() in {x.casefold() for x in out}:
                            continue
                        if len(phrase.split()) > 4:
                            phrase = " ".join(phrase.split()[:4])
                        if phrase:
                            out.append(phrase)
                    if out:
                        self.used_model = model
                        self.failures = 0
                        self.note = ""
                        return out[:3]
                    last_problem = "Gemini returned no new search phrases"
                except Exception:
                    last_problem = "Gemini returned an unreadable search response"
                # A malformed HTTP 200 is not transient; move to the next model.
                break

            if self.calls >= MAX_GEMINI_CALLS - 1 or rate_limited:
                break

        self.failures += 1
        self.note = (
            "Gemini could not generate improved Pixabay searches "
            "(models tried: %s; last %s)"
            % (", ".join(models_to_try), last_problem)
        )
        raise RuntimeError(self.note)
