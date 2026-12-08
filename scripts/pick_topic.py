"""Pick the next topic, research it with Tavily, and start the script generator.
Runs on a schedule (see .github/workflows/daily.yml). Keeps data/topics.json up to date:
- never picks the same topic twice
- when fewer than MIN_READY topics are Ready, asks DeepSeek for new ones
Writes output/pick-context.json with the selected topic ID and title.
Needs WEKOYA_API_KEY, TAVILY_API_KEY and GH_TOKEN."""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
if __package__:
    from scripts.stickman.live_approval import require_live_api_approval
else:
    from stickman.live_approval import require_live_api_approval

from topic_queue import load_config, choose_slot, niche_for_slot, add_topics as queue_add, refill_from_curated

TOPICS = "data/topics.json"
MIN_READY = 4
NEW_PER_REFILL = 12
WEKOYA_URL = "https://wekoya-api.wekoya.tech/v1/chat/completions"
APPROVED_MODELS = {"deepseek-v4.1-flash"}
MODEL = os.environ.get("WEKOYA_TOPIC_MODEL", "deepseek-v4.1-flash").strip()
if MODEL not in APPROVED_MODELS:
    raise RuntimeError("Topic model is not approved")
GOOD_DOMAINS = [
    "nasa.gov", "noaa.gov", "nih.gov", "cdc.gov", "usgs.gov", "esa.int", "who.int", "si.edu", "smithsonianmag.com",
    "nature.com", "science.org", "scientificamerican.com", "nationalgeographic.com", "britannica.com", "bbc.com",
    "livescience.com", "sciencenews.org", "newscientist.com", "space.com", "nhm.ac.uk", "amnh.org", "royalsociety.org",
    "mit.edu", "harvard.edu", "stanford.edu", "berkeley.edu", "ox.ac.uk", "cam.ac.uk", "wikipedia.org",
]
log = []


def say(msg):
    log.append(msg)
    print(msg, flush=True)


def load_topics():
    return json.load(open(TOPICS))


def save_topics(items):
    json.dump(items, open(TOPICS, "w"), indent=2, ensure_ascii=False)
    open(TOPICS, "a").write("\n")


def next_id(items):
    nums = [int(t["id"][1:]) for t in items if t["id"][1:].isdigit()]
    return "T%03d" % ((max(nums) if nums else 0) + 1)


def add_new_topics(items, new):
    return queue_add(items, new, globals().get("ACTIVE_NICHE", "general"),
                     globals().get("ACTIVE_SLOT", "manual"))

def parse_array(content):
    obj, _ = json.JSONDecoder().raw_decode(content[content.find("["):])   # first complete array only
    return obj


def post_json(url, payload, headers, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=dict(headers, **{"Content-Type": "application/json", "Accept": "application/json"}))
    try:
        with urllib.request.urlopen(req, timeout=min(timeout, 90)) as response:
            body = response.read(65537)
            if len(body) > 65536:
                return response.status, {"error": "response exceeds 64 KiB limit"}
            return response.status, json.loads(body.decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            body = e.read(65537)
            if len(body) > 65536: return e.code, {"error": "error body exceeds limit"}
            return e.code, json.loads(body.decode("utf-8"))
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"error": type(e).__name__}


def ask_deepseek(system, user):
    key = os.environ.get("WEKOYA_API_KEY", "").strip()
    if not key:
        say("WEKOYA_API_KEY missing; curated refill will be used")
        return None
    require_live_api_approval()
    code, response = post_json(WEKOYA_URL, {"model": MODEL, "max_tokens": 2500,
        "messages": [{"role":"system","content":system},{"role":"user","content":user}]},
        {"Authorization":"Bearer "+key}, timeout=90)
    if code != 200:
        say("Topic model status %s; no retry" % code)
        return None
    try:
        return response["choices"][0]["message"]["content"]
    except (KeyError, TypeError, IndexError):
        say("Topic model response incomplete")
        return None

def refill(items):
    existing = "\n".join("- " + item.get("topic","") for item in items)
    prompt = ("Suggest safe, fact-checkable Shorts topics for niche " + ACTIVE_NICHE +
      ". Prefer topics explainable with stickman scenes, props and diagrams. Return only a JSON array of objects containing topic and search query. Avoid all existing titles.")
    content = ask_deepseek(prompt, "Existing topics:\n" + existing)
    count = 0
    if content:
        try:
            count = add_new_topics(items, parse_array(content))
        except Exception as exc:
            say("Model topic list rejected (%s)" % type(exc).__name__)
    if count < MIN_READY:
        count += refill_from_curated(items, ACTIVE_NICHE, ACTIVE_SLOT, MIN_READY-count)
    say("Refill added %d topics" % count)
    return count

def research(query):
    key = os.environ.get("TAVILY_API_KEY", "")
    for label, domains in (("reputable sites", GOOD_DOMAINS), ("any site", None)):
        payload = {"query": query, "search_depth": "basic", "max_results": 5}
        if domains:
            payload["include_domains"] = domains
        code, resp = post_json("https://api.tavily.com/search", payload, {"Authorization": "Bearer " + key}, 60)
        results = [r for r in resp.get("results", []) if r.get("content")] if code == 200 else []
        if code != 200:
            say("Tavily answered %s for the %s search" % (code, label))
        if len(results) >= 2:
            return label, results
        say("Only %d results from %s" % (len(results), label))
    return None, []


def main():
    global ACTIVE_NICHE, ACTIVE_SLOT
    config = load_config()
    ACTIVE_SLOT = choose_slot(os.environ.get("SCHEDULE_CRON",""), os.environ.get("STICKMAN_SLOT",""), config)
    ACTIVE_NICHE = niche_for_slot(ACTIVE_SLOT, config)
    items = load_topics()
    ready = [t for t in items if t["status"] == "Ready"]
    if len(ready) < MIN_READY:
        say("Only %d topics Ready for %s/%s; refill needed" % (len(ready), ACTIVE_SLOT, ACTIVE_NICHE))
        refill(items)
        save_topics(items)
    for attempt in range(3):
        ready = [t for t in items if t["status"] == "Ready"]
        if not ready:
            say("No topics left")
            sys.exit(1)
        t = ready[0]
        label, results = research(t["query"])
        if not results:
            t["status"] = "No good sources"
            save_topics(items)
            say("%s skipped: no usable sources" % t["id"])
            continue
        facts = "\n\n".join("Source: %s\n%s" % (r["url"], r["content"].strip()) for r in results)[:9000]
        say("Picked %s: %s (%d sources from %s)" % (t["id"], t["topic"], len(results), label))
        os.makedirs("output", exist_ok=True)
        json.dump({"id":t["id"],"topic":t["topic"],"niche":ACTIVE_NICHE,"slot":ACTIVE_SLOT}, open("output/pick-context.json","w"))
        command = ["gh", "workflow", "run", "script-generator.yml", "--ref", "main",
                   "-f", "topic=" + t["topic"], "-f", "topic_id=" + t["id"], "-f", "niche=" + ACTIVE_NICHE, "-f", "slot=" + ACTIVE_SLOT, "-f", "facts=" + facts]
        r = subprocess.run(command, capture_output=True, text=True)
        if r.returncode != 0:
            say("Could not start the script generator: %s" % r.stderr.strip()[-300:])
            sys.exit(1)
        t["status"] = "Used"
        t["picked_at"] = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
        t["sources"] = [x["url"] for x in results]
        save_topics(items)
        say("Script generator started")
        return
    say("No topic had usable sources")
    sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    finally:
        os.makedirs("output", exist_ok=True)
        open("output/pick-status.txt", "w").write("\n".join(log) + "\n")
