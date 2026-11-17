"""Step 6: output/script.json -> output/footage/footage.json (one Pixabay clip per scene).
For each scene:
1. Pixabay candidates are found and filtered by tags (topic word among the first 6 tags, no cartoon/food/ride/AI tags).
2. Gemini looks at one preview frame of up to 4 candidates and picks the one that fits the sentence, or says none does.
3. If none fits, Gemini's reason goes to DeepSeek, which writes better search phrases, and the search runs again (2 more rounds).
4. A scene that still has no fitting clip counts as failed. If more than MAX_FAILED_SCENES scenes fail, the topic is dropped:
   output/footage/drop.json is written and the script exits with code 3 (make_gate.sh then drops the topic and starts the next one).
If Gemini is unavailable the old behaviour applies (best tag-checked clip, scenes with no clip reuse a neighbour) and nothing is dropped.
FOOTAGE_AVOID=<path to an earlier footage.json> makes it pick different clips (used for the quality-gate retry)."""
import json
import os
import re
import subprocess
import sys
import urllib.parse

import clip_judge

TOP_TAGS = 6
FALLBACK_TOP_TAGS = 2
CANDIDATES = 4          # clips shown to Gemini per round
EXTRA_ROUNDS = 2        # improved-search rounds after the first
MAX_FAILED_SCENES = 1   # more failed scenes than this drops the topic
key = os.environ.get("PIXABAY_API_KEY", "")
log = []
os.makedirs("output/footage", exist_ok=True)
os.makedirs("work/judge", exist_ok=True)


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
topic_label = script.get("title") or topic or "a science fact"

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


def is_1080p_or_better(file_info):
    """True for 1920x1080 landscape, 1080x1920 portrait, and higher-resolution sources."""
    width, height = int(file_info["width"]), int(file_info["height"])
    return min(width, height) >= 1080 and max(width, height) >= 1920


def best_file(hit):
    """Prefer 1080p+ variants while keeping source downloads manageable."""
    variants = []
    for size in ("large", "medium", "small"):
        file_info = hit["videos"].get(size) or {}
        if file_info.get("url"):
            variants.append((size, file_info))

    if not variants:
        return None, None

    preferred = [(size, file_info) for size, file_info in variants
                 if is_1080p_or_better(file_info)]
    manageable = [(size, file_info) for size, file_info in preferred
                  if max(file_info["width"], file_info["height"]) <= 2200]
    if manageable:
        return manageable[0]

    if preferred:
        return min(preferred, key=lambda item: item[1]["width"] * item[1]["height"])

    # No 1080p+ version exists: retain the previous best-available fallback.
    for size, file_info in variants:
        if max(file_info["width"], file_info["height"]) <= 2200:
            return size, file_info
    return variants[0]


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


def rank(query, must_words, top, seen):
    """All acceptable clips for a search, best first, as (score, hit, size, file)."""
    out = []
    for hit in search(query):
        if hit["id"] in used or hit["id"] in seen:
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
        source_1080p = is_1080p_or_better(f)
        # Strongly prefer 1080p+ sources; Gemini can still choose a more relevant clip.
        resolution_bonus = 20 if source_1080p else 0
        score = resolution_bonus + (3 if portrait else 0) + (2 if max(f["width"], f["height"]) >= 1280 else 0) + min(hit.get("views", 0) / 100000.0, 1)
        out.append((score, hit, size, f))
    out.sort(key=lambda x: -x[0])
    return out


def add_unique(pool, ranked, label, limit):
    have = {p[1]["id"] for p in pool}
    for score, hit, size, f in ranked:
        if len(pool) >= limit:
            break
        if hit["id"] not in have:
            pool.append((score, hit, size, f, label))
            have.add(hit["id"])


def choose(pool, sentence, visual, scene_no, rnd):
    """Returns (candidate or None, reason, status). Status: picked, none (Gemini rejected all), empty, unchecked."""
    if not pool:
        return None, "no candidate clips were found", "empty"
    if not JUDGE.available:
        return pool[0], "", "unchecked"
    cands = []
    for k, p in enumerate(pool):
        hit, size, f = p[1], p[2], p[3]
        thumb = (hit["videos"].get(size) or {}).get("thumbnail") or f.get("thumbnail") \
            or "https://i.vimeocdn.com/video/%s_640x360.jpg" % hit.get("picture_id", "")
        path = "work/judge/s%d_r%d_%d.jpg" % (scene_no, rnd, k)
        if clip_judge.fetch_image(thumb, path):
            cands.append({"image": path, "tags": ", ".join((hit.get("tags") or "").split(",")[:6]), "pool_index": k})
    if not cands:
        return pool[0], "", "unchecked"          # no preview pictures could be fetched
    res = JUDGE.judge(topic_label, sentence, visual, cands)
    if res is None:
        return pool[0], "", "unchecked"
    if res["best"] == 0:
        return None, res["reason"], "none"
    return pool[cands[res["best"] - 1]["pool_index"]], res["reason"], "picked"


JUDGE = clip_judge.Gemini()
log.append("Gemini clip check: %s" % ("on (models: %s)" % ", ".join(JUDGE.models[:3]) if JUDGE.models
                                      else "off (%s); using tag checks only" % JUDGE.note))

# first words that describe the subject rather than name it, so they can't be searched alone
ADJ_FIRST = {"blue", "red", "green", "yellow", "dark", "white", "black", "night", "close", "big", "small",
             "old", "hot", "cold", "slow", "fast", "golden", "bright"}

chosen = []
for i, sc in enumerate(scenes):
    visual = (sc.get("visual") or "").strip()
    fb = (sc.get("fallback") or "").strip()
    sentence = (sc.get("text") or "").strip()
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

    seen, tried, pool = set(), [], []
    for q, must_words, top, label in attempts:
        tried.append(q)
        add_unique(pool, rank(q, must_words, top, seen), "%s '%s'" % (label, q), CANDIDATES)
        if len(pool) >= CANDIDATES:
            break
    seen |= {p[1]["id"] for p in pool}
    cand, reason, status = choose(pool, sentence, visual, i, 0)

    rnd = 0
    while cand is None and rnd < EXTRA_ROUNDS and JUDGE.available:
        rnd += 1
        new_queries = clip_judge.improve_queries(topic_label, sentence, visual, reason, tried)
        if not new_queries:
            break
        pool = []
        for q in new_queries:
            tried.append(q)
            qw = [w for w in re.findall(r"[a-z]+", q.lower()) if w not in SKIP_WORDS]
            # Gemini judges the picture, so the tag rule is relaxed: the search's first word within the first 10 tags
            sub = []
            add_unique(sub, rank(q, qw[:1], 10, seen), "improved search '%s'" % q, 2)
            for item in sub:
                if len(pool) < CANDIDATES:
                    pool.append(item)
        seen |= {p[1]["id"] for p in pool}
        log.append("scene %d round %d: Gemini said '%s'; new searches: %s" % (i, rnd + 0, reason, ", ".join(new_queries)))
        cand, reason, status = choose(pool, sentence, visual, i, rnd)

    if cand is None:
        why = reason or "no clip passed the tag check"
        log.append("scene %d: NO FITTING CLIP for '%s' (%s)" % (i, visual, why))
        chosen.append({"scene": i, "term": visual, "found": False, "sentence": sentence, "judge_reason": why,
                       "judge_status": status, "searches_tried": tried})
        continue
    score, hit, size, f, how = cand
    used.add(hit["id"])
    chosen.append({
        "scene": i, "term": visual, "found": True, "matched_by": how, "tag_checked": True,
        "judge_status": status, "judge_reason": reason, "rounds": rnd,
        "id": hit["id"], "tags": hit.get("tags"), "page_url": hit["pageURL"], "creator": hit.get("user"),
        "duration": hit["duration"], "size_label": size,
        "width": f["width"], "height": f["height"],
        "source_1080p_or_better": is_1080p_or_better(f),
        "bytes": f.get("size"), "url": f["url"],
    })
    resolution_note = "1080p+" if is_1080p_or_better(f) else "below-1080p fallback"
    log.append("scene %d '%s' -> clip %s (%dx%d, %ss, %s) via %s | %s%s | first tags: %s" % (
        i, visual, hit["id"], f["width"], f["height"], hit["duration"], resolution_note, how, status,
        (" (" + reason + ")") if reason else "", ", ".join((hit.get("tags") or "").split(",")[:TOP_TAGS])))

json.dump(chosen, open("output/footage/footage.json", "w"), indent=2)
found = sum(1 for c in chosen if c["found"])
failed = [c for c in chosen if not c["found"]]
log.insert(1, "Gemini calls: %d (model used: %s)" % (JUDGE.calls, JUDGE.used_model or "none"))
log.insert(0, "Clips found: %d of %d scenes (topic word: %s)" % (found, len(scenes), topic or "none"))

if JUDGE.models and len(failed) > MAX_FAILED_SCENES:
    json.dump({"failed_scenes": [{"scene": c["scene"], "sentence": c.get("sentence", ""), "visual": c["term"],
                                  "reason": c.get("judge_reason", ""), "searches_tried": c.get("searches_tried", [])}
                                 for c in failed]},
              open("output/footage/drop.json", "w"), indent=2)
    log.insert(0, "TOPIC DROPPED: %d scenes had no fitting clip (limit %d)" % (len(failed), MAX_FAILED_SCENES))
    finish(3)
finish(0 if found >= 3 else 1)
