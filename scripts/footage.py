"""Step 6: output/script.json -> output/footage/footage.json (one Pixabay clip per scene, checked against clip tags).
If the script names a topic_word (for example lightning), a clip is only accepted when that word is among its first
6 tags, so the footage always stays on the subject. Scenes with no match reuse a neighbouring clip in the render.
Without a topic_word (older scripts) the old rules apply: subject word in the first 6 tags, fallback in the first 2.
FOOTAGE_AVOID=<path to an earlier footage.json> makes it pick different clips (used for the quality-gate retry)."""
import json
import os
import re
import subprocess
import sys
import urllib.parse

TOP_TAGS = 6
FALLBACK_TOP_TAGS = 2
key = os.environ.get("PIXABAY_API_KEY", "")
log = []
os.makedirs("output/footage", exist_ok=True)


def finish(code=0):
    open("output/footage/footage-status.txt", "w").write("\n".join(log) + "\n")
    print("\n".join(log))
    sys.exit(code)


if not key:
    log.append("SECRET MISSING: PIXABAY_API_KEY")
    finish(1)

script = json.load(open("output/script.json"))
scenes = script.get("scenes") or [{"visual": t, "fallback": "", "text": ""} for t in script["visual_terms"]]
topic = re.sub(r"[^a-z]", "", str(script.get("topic_word") or "").lower())

cache = {}


def search(q):
    if q in cache:
        return cache[q]
    url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
        {"key": key, "q": q, "per_page": 50, "safesearch": "true"})
    r = subprocess.run(["curl", "-sS", "-m", "60", "-w", "\n%{http_code}", url], capture_output=True, text=True)
    body, _, code = r.stdout.rpartition("\n")
    if code != "200":
        log.append("search '%s' -> HTTP %s %s" % (q, code, body[:150]))
        cache[q] = []
        return []
    cache[q] = json.loads(body).get("hits", [])
    return cache[q]


def best_file(hit):
    """Prefer a file no larger than about 2200 px on its long side (keeps downloads and renders fast)."""
    fallback = (None, None)
    for size in ("large", "medium", "small"):
        f = hit["videos"].get(size) or {}
        if not f.get("url"):
            continue
        if max(f["width"], f["height"]) <= 2200:
            return size, f
        if fallback[0] is None:
            fallback = (size, f)
    return fallback


def words_of(tag_text):
    return set(re.findall(r"[a-z]+", tag_text.lower()))


def top_words(hit, top):
    """Whole words from the clip's first tags only."""
    tags = [t for t in (hit.get("tags") or "").split(",")][:top]
    return words_of(" ".join(tags))


def has_word(words, w):
    w = w.lower()
    forms = {w, w + "s", w + "es"}
    if w.endswith("s"):
        forms.add(w[:-1])
    if w.endswith("es"):
        forms.add(w[:-2])
    return bool(forms & words)


# tags that mean the clip is not real footage of the subject (or is food, toys, rides, logos)
BAD = {"ai", "generated", "midjourney", "cartoon", "3d", "animation", "animated", "christmas", "santa",
       "bbq", "grill", "grilled", "barbecue", "restaurant", "cooking", "cooked", "recipe", "cuisine",
       "gourmet", "toy", "illustration", "logo", "intro", "render", "carousel", "fair", "fairground",
       "funfair", "festival", "ride", "amusement", "merry", "simulation"}

SKIP_WORDS = {"a", "an", "the", "of", "in", "on", "up", "with", "and"}
used = set()
avoid = os.environ.get("FOOTAGE_AVOID", "")
if avoid and os.path.exists(avoid):
    try:
        for c in json.load(open(avoid)):
            if c.get("id"):
                used.add(c["id"])
        log.append("Retry: avoiding %d clips from the first attempt" % len(used))
    except Exception:
        pass


def pick(query, must_words, top):
    best, best_score = None, -1
    for hit in search(query):
        if hit["id"] in used:
            continue
        if BAD & words_of(hit.get("tags") or ""):
            continue
        tw = top_words(hit, top)
        if must_words and not all(has_word(tw, w) for w in must_words):
            continue
        size, f = best_file(hit)
        if not f or not (4 <= hit.get("duration", 0) <= 40):
            continue
        portrait = f["height"] > f["width"]
        score = (3 if portrait else 0) + (2 if max(f["width"], f["height"]) >= 1280 else 0) \
            + min(hit.get("views", 0) / 100000.0, 1)
        if score > best_score:
            best_score, best = score, (hit, size, f)
    return best


# first words that describe the subject rather than name it, so they can't be searched alone
ADJ_FIRST = {"blue", "red", "green", "yellow", "dark", "white", "black", "night", "close", "big", "small",
             "old", "hot", "cold", "slow", "fast", "golden", "bright"}

chosen = []
for i, sc in enumerate(scenes):
    visual = (sc.get("visual") or "").strip()
    fb = (sc.get("fallback") or "").strip()
    vwords = [w for w in re.findall(r"[a-z]+", visual.lower()) if w not in SKIP_WORDS]
    main = vwords[0] if vwords else ""
    # each attempt: (search query, words that must ALL be whole words among the clip's first tags, tags to look at, label)
    if topic:
        must = list(dict.fromkeys(vwords + [topic]))
        attempts = [(visual if topic in vwords else topic + " " + visual, must, TOP_TAGS, "visual + topic"),
                    (topic, [topic], TOP_TAGS, "topic only")]
    else:
        attempts = [(visual, [main], TOP_TAGS, "subject")] if vwords else []
        if len(vwords) > 1 and main in ADJ_FIRST:
            attempts = [(visual, vwords, TOP_TAGS, "all words")]
        elif len(vwords) > 1:
            attempts.insert(0, (visual, vwords, TOP_TAGS, "all words"))
        if fb:
            attempts.append((fb, [fb.lower()], FALLBACK_TOP_TAGS, "fallback"))
    got, how = None, None
    for q, must_words, top, label in attempts:
        got = pick(q, must_words, top)
        if got:
            how = "%s '%s'" % (label, q)
            break
    if not got:
        log.append("scene %d: NO CLIP for '%s' (nothing passed the tag check; the render reuses a nearby clip)" % (i, visual))
        chosen.append({"scene": i, "term": visual, "found": False})
        continue
    hit, size, f = got
    used.add(hit["id"])
    chosen.append({
        "scene": i, "term": visual, "found": True, "matched_by": how, "tag_checked": True,
        "id": hit["id"], "tags": hit.get("tags"), "page_url": hit["pageURL"], "creator": hit.get("user"),
        "duration": hit["duration"], "size_label": size,
        "width": f["width"], "height": f["height"], "bytes": f.get("size"), "url": f["url"],
    })
    log.append("scene %d '%s' -> clip %s (%dx%d, %ss) via %s | first tags: %s" % (
        i, visual, hit["id"], f["width"], f["height"], hit["duration"], how,
        ", ".join((hit.get("tags") or "").split(",")[:TOP_TAGS])))

json.dump(chosen, open("output/footage/footage.json", "w"), indent=2)
found = sum(1 for c in chosen if c["found"])
log.insert(0, "Clips found: %d of %d scenes (topic word: %s; subject in first %d tags, no cartoon/food/ride/AI tags)" % (
    found, len(scenes), topic or "none", TOP_TAGS))
finish(0 if found >= 3 else 1)
