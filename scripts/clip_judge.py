"""Helpers that judge stock clips BEFORE rendering.
- Gemini (free key) looks at one preview frame per candidate clip and says which one fits the scene, or that none does.
- DeepSeek writes better search phrases when none fit, using Gemini's reason.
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
GONKA_URL = "https://hskyauefqcgbvgvxkluj.supabase.co/functions/v1/gonka/chat/completions"
GONKA_MODEL = "deepseek-ai/DeepSeek-V4-Flash-0731"
MAX_GEMINI_CALLS = 40      # per video; a safety limit for the free tier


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
    chosen = stable[:3] + latest + lite[:2]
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
        # Try stable Flash models first, then the listed latest/Flash-Lite fallbacks.
        models_to_try = self.models[:5]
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
                if code in (0, 429, 500, 502, 503, 504) and attempt == 0:
                    delay = 15 if code == 429 else 8
                    print("Gemini model %s returned HTTP %s; retrying in %ss" % (model, code, delay))
                    time.sleep(delay)
                    continue
                break
        self.failures += 1
        self.note = "Gemini did not answer (models tried: %s; last HTTP %s)" % (", ".join(models_to_try), code)
        return None


def improve_queries(topic, sentence, visual, reason, tried):
    """Ask DeepSeek for 3 better stock-footage search phrases after Gemini rejected every candidate."""
    key = os.environ.get("GONKA_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GONKA_API_KEY is missing; improved searches cannot run")
    system = ("A free stock-video library is searched by keyword. A YouTube Short is about: %s. For one scene, the searches "
              "listed below returned clips that did not fit, and a reviewer said why. Suggest 3 NEW search phrases of one to three "
              "words each that the library would plausibly contain and that would show what the scene needs as real footage. "
              "Use concrete filmable things, keep the topic or a close synonym where it makes sense, and do not repeat tried "
              "searches. Output only a JSON array of 3 strings. Keep your private reasoning short." % topic)
    user = "Scene sentence: %s\nIntended shot: %s\nSearches already tried: %s\nWhy they failed: %s" % (
        sentence, visual, ", ".join(tried), reason)
    last_code = 0
    for attempt in range(3):
        last_code, resp = http_json(GONKA_URL, {"model": GONKA_MODEL, "max_tokens": 6000, "messages": [
            {"role": "system", "content": system}, {"role": "user", "content": user}]},
            {"Authorization": "Bearer " + key}, 180)
        if last_code == 200:
            try:
                items = first_json(resp["choices"][0]["message"]["content"], "[")
                out = [str(x).strip() for x in items if str(x).strip()
                       and str(x).strip().lower() not in {t.lower() for t in tried}]
                if not out:
                    raise RuntimeError("DeepSeek returned no new search phrases")
                return out[:3]
            except RuntimeError:
                raise
            except Exception as exc:
                raise RuntimeError("DeepSeek returned an unreadable search-phrase response: %s" % type(exc).__name__)
        if attempt < 2:
            time.sleep(15)
    raise RuntimeError("DeepSeek improved-search request failed (HTTP %s)" % last_code)
