"""Cloudflare Workers AI Llama Vision judge for stock-footage preview frames.

Checks one still preview per candidate, not every frame of the full-motion clip.
Unavailable credentials, API errors, or uncertain visual matches fail closed.
"""
import base64
import json
import os
import re
import subprocess
import urllib.error
import urllib.request

MODEL_ID = "@cf/meta/llama-3.2-11b-vision-instruct"
MAX_CALLS = 30


def fetch_image(url, path):
    result = subprocess.run(["curl", "-fsSL", "-m", "30", "-o", path, url], capture_output=True, text=True)
    return result.returncode == 0 and os.path.exists(path) and os.path.getsize(path) > 2000


def first_json(content):
    start = content.find("{")
    if start < 0:
        raise ValueError("No JSON value in model response")
    value, _ = json.JSONDecoder().raw_decode(content[start:])
    return value


class CloudflareJudge:
    def __init__(self):
        self.account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
        self.key = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
        self.calls = 0
        self.failures = 0
        self.note = "" if self.account_id and self.key else "CLOUDFLARE_ACCOUNT_ID or CLOUDFLARE_API_TOKEN is missing"
        self.used_model = ""

    @property
    def available(self):
        return bool(self.account_id and self.key) and self.failures < 3 and self.calls < MAX_CALLS

    def _chat(self, prompt, candidates):
        if not self.available:
            self.note = self.note or "Cloudflare Vision checker unavailable or call budget reached"
            return None
        content = [{"type": "text", "text": prompt}]
        for index, candidate in enumerate(candidates, 1):
            content.append({"type": "text", "text": "Candidate %d tags: %s" % (index, candidate.get("tags", ""))})
            with open(candidate["image"], "rb") as image_file:
                encoded = base64.b64encode(image_file.read()).decode("ascii")
            content.append({
                "type": "image_url",
                "image_url": {"url": "data:image/jpeg;base64," + encoded},
            })

        payload = {
            "messages": [{"role": "user", "content": content}],
            "temperature": 0,
            "max_tokens": 220,
        }
        url = "https://api.cloudflare.com/client/v4/accounts/%s/ai/run/%s" % (
            self.account_id, MODEL_ID)
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + self.key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        self.calls += 1
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                body = json.load(response)
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8", "replace")[:240]
            except Exception:
                detail = ""
            self.failures += 1
            self.note = "Cloudflare Workers AI returned HTTP %s %s" % (exc.code, detail)
            return None
        except Exception as exc:
            self.failures += 1
            self.note = "Cloudflare Workers AI request failed: %s" % type(exc).__name__
            return None

        result = body.get("result", {}) if isinstance(body, dict) else {}
        output = result.get("response") if isinstance(result, dict) else None
        if not isinstance(output, str) or not output.strip():
            self.failures += 1
            self.note = "Cloudflare Workers AI returned no readable response"
            return None
        self.used_model = MODEL_ID
        self.note = ""
        return output

    def judge(self, topic, sentence, visual, candidates):
        """Return best=1..N only for a clear match; best=0 means reject all."""
        if not self.available or not candidates:
            return None
        if len(candidates) > 3:
            self.note = "Vision checker accepts at most 3 images per request"
            return None
        prompt = (
            "You are a strict stock-footage reviewer for a factual YouTube Short.\\n"
            "Topic: %s\\nNarration: %s\\nRequired visual: %s\\n"
            "Each candidate is a single still preview frame plus stock tags. "
            "Approve only a candidate that clearly depicts the actual subject or action requested. "
            "Do not approve merely because the image shares a broad category, setting, colour, or keyword. "
            "Reject different species, similar-looking but different objects, generic nature footage, "
            "cartoons, CGI, illustrations, toys, food, logos, and anything uncertain. "
            "If no candidate is clearly relevant, return best=0. "
            "Return JSON only: {\\\"best\\\": 0, \\\"reason\\\": \\\"short reason\\\"}. "
            "best must be an integer from 0 to %d."
        ) % (topic, sentence, visual, len(candidates))
        output = self._chat(prompt, candidates)
        if output is None:
            return None
        try:
            result = first_json(output)
            raw_best = result.get("best", 0)
            if isinstance(raw_best, bool):
                raise ValueError("boolean best value")
            best = int(raw_best)
            if best < 0 or best > len(candidates):
                best = 0
            reason = re.sub(r"\\s+", " ", str(result.get("reason", ""))).strip()[:180]
            return {"best": best, "reason": reason}
        except Exception:
            self.failures += 1
            self.note = "Cloudflare Vision returned unreadable clip-check JSON"
            return None
