"""Select Pixabay stock footage using strict subject-tag matching; no external AI judge."""
import json
import os
import re
import subprocess
import sys
import urllib.parse

TOP_TAGS = 6
FALLBACK_TOP_TAGS = 2
CANDIDATES = 1
key = os.environ.get("PIXABAY_API_KEY", "")
log = []
os.makedirs("output/footage", exist_ok=True)


def finish(code=0):
    with open("output/footage/footage-status.txt", "w", encoding="utf-8") as handle:
        handle.write("\n".join(log) + "\n")
    print("\n".join(log))
    sys.exit(code)


if not key:
    log.append("SECRET MISSING: PIXABAY_API_KEY")
    finish(1)

with open("output/script.json", encoding="utf-8") as handle:
    script = json.load(handle)
scenes = script.get("scenes") or [
    {"visual": term, "fallback": "", "text": ""}
    for term in script.get("visual_terms", [])
]
topic = " ".join(re.findall(r"[a-z]+", str(script.get("topic_word") or "").lower()))
cache = {}


def search(query):
    if query in cache:
        return cache[query]
    url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
        {"key": key, "q": query, "per_page": 50, "safesearch": "true"}
    )
    result = subprocess.run(
        ["curl", "-sS", "-m", "60", "-w", "\n%{http_code}", url],
        capture_output=True, text=True
    )
    body, _, code = result.stdout.rpartition("\n")
    if result.returncode != 0 or code != "200":
        log.append("BLOCKED: Pixabay search '%s' -> HTTP %s %s" % (query, code, body[:150]))
        finish(1)
    try:
        cache[query] = json.loads(body).get("hits", [])
    except Exception:
        log.append("BLOCKED: Pixabay returned invalid JSON for search '%s'" % query)
        finish(1)
    return cache[query]


def words_of(value):
    return set(re.findall(r"[a-z]+", value.lower()))


def has_word(words, word):
    word = word.lower()
    forms = {word, word + "s", word + "es"}
    if word.endswith("s"):
        forms.add(word[:-1])
    if word.endswith("es"):
        forms.add(word[:-2])
    return bool(forms & words)


def best_file(hit):
    fallback = (None, None)
    for size in ("large", "medium", "small"):
        file_info = (hit.get("videos") or {}).get(size) or {}
        if not file_info.get("url"):
            continue
        if max(file_info["width"], file_info["height"]) <= 2200:
            return size, file_info
        if fallback[0] is None:
            fallback = (size, file_info)
    return fallback


BAD = {
    "ai", "generated", "midjourney", "cartoon", "3d", "animation", "animated",
    "christmas", "santa", "bbq", "grill", "grilled", "barbecue", "restaurant",
    "cooking", "cooked", "recipe", "cuisine", "gourmet", "toy", "illustration",
    "logo", "intro", "render", "carousel", "fair", "fairground", "funfair",
    "festival", "ride", "amusement", "merry", "simulation"
}
SKIP_WORDS = {"a", "an", "the", "of", "in", "on", "up", "with", "and"}
used = set()
avoid = os.environ.get("FOOTAGE_AVOID", "")
if avoid and os.path.exists(avoid):
    try:
        with open(avoid, encoding="utf-8") as handle:
            used = {item.get("id") for item in json.load(handle) if item.get("id")}
        log.append("Retry: avoiding %d clips from the first attempt" % len(used))
    except Exception:
        pass


def rank(query, required_words, tag_limit, seen):
    ranked = []
    for hit in search(query):
        if hit.get("id") in used or hit.get("id") in seen:
            continue
        tags = hit.get("tags") or ""
        if BAD & words_of(tags):
            continue
        first_tags = [tag for tag in tags.split(",")][:tag_limit]
        tag_words = words_of(" ".join(first_tags))
        if required_words and not all(has_word(tag_words, word) for word in required_words):
            continue
        size, file_info = best_file(hit)
        if not file_info or not (4 <= hit.get("duration", 0) <= 40):
            continue
        portrait = file_info["height"] > file_info["width"]
        score = (3 if portrait else 0)
        score += 2 if max(file_info["width"], file_info["height"]) >= 1280 else 0
        score += min(hit.get("views", 0) / 100000.0, 1)
        ranked.append((score, hit, size, file_info))
    ranked.sort(key=lambda item: -item[0])
    return ranked


ADJ_FIRST = {
    "blue", "red", "green", "yellow", "dark", "white", "black", "night",
    "close", "big", "small", "old", "hot", "cold", "slow", "fast", "golden", "bright"
}
chosen = []
for scene_number, scene in enumerate(scenes):
    visual = (scene.get("visual") or "").strip()
    fallback = (scene.get("fallback") or "").strip()
    sentence = (scene.get("text") or "").strip()
    visual_words = [
        word for word in re.findall(r"[a-z]+", visual.lower())
        if word not in SKIP_WORDS
    ]
    main_word = visual_words[0] if visual_words else ""

    if topic:
        topic_words = topic.split()
        required = list(dict.fromkeys(visual_words + topic_words))
        query = visual if all(word in visual_words for word in topic_words) else topic + " " + visual
        attempts = [(query, required, TOP_TAGS, "visual + topic")]
        if fallback and fallback.casefold() != visual.casefold():
            attempts.append((fallback, topic_words, TOP_TAGS, "scene fallback"))
    else:
        attempts = [(visual, visual_words or [main_word], TOP_TAGS, "subject")] if visual_words else []
        if fallback:
            attempts.append((fallback, [fallback.lower()], FALLBACK_TOP_TAGS, "fallback"))

    seen = set()
    candidates = []
    tried = []
    for query, required, tag_limit, label in attempts:
        tried.append(query)
        for item in rank(query, required, tag_limit, seen):
            if item[1].get("id") not in seen:
                candidates.append((*item, label))
                seen.add(item[1].get("id"))
            if len(candidates) >= CANDIDATES:
                break
        if candidates:
            break

    if not candidates:
        log.append("scene %d: NO FITTING CLIP for '%s' (no strict subject-tag match)" %
                   (scene_number, visual))
        chosen.append({
            "scene": scene_number, "term": visual, "found": False,
            "sentence": sentence, "judge_reason": "no strict subject-tag match",
            "judge_status": "none", "searches_tried": tried
        })
        continue

    score, hit, size, file_info, matched_by = candidates[0]
    used.add(hit["id"])
    chosen.append({
        "scene": scene_number, "term": visual, "found": True,
        "matched_by": matched_by, "tag_checked": True,
        "judge_status": "tag_matched",
        "judge_reason": "selected by strict Pixabay tag and quality filters",
        "id": hit["id"], "tags": hit.get("tags"),
        "page_url": hit.get("pageURL"), "creator": hit.get("user"),
        "duration": hit["duration"], "size_label": size,
        "width": file_info["width"], "height": file_info["height"],
        "bytes": file_info.get("size"), "url": file_info["url"]
    })
    log.append(
        "scene %d '%s' -> clip %s (%dx%d, %ss) via %s | strict tag match | first tags: %s" %
        (scene_number, visual, hit["id"], file_info["width"], file_info["height"],
         hit["duration"], matched_by, ", ".join((hit.get("tags") or "").split(",")[:TOP_TAGS]))
    )

with open("output/footage/footage.json", "w", encoding="utf-8") as handle:
    json.dump(chosen, handle, indent=2)
found = sum(1 for item in chosen if item["found"])
failed = [item for item in chosen if not item["found"]]
log.insert(0, "Clips found: %d of %d scenes (topic word: %s)" %
           (found, len(scenes), topic or "none"))
if failed:
    with open("output/footage/drop.json", "w", encoding="utf-8") as handle:
        json.dump({
            "failed_scenes": [
                {"scene": item["scene"], "sentence": item.get("sentence", ""),
                 "visual": item["term"], "reason": item.get("judge_reason", ""),
                 "searches_tried": item.get("searches_tried", [])}
                for item in failed
            ]
        }, handle, indent=2)
    log.insert(0, "TOPIC DROPPED: %d scene(s) had no fitting clip" % len(failed))
    finish(3)
finish(0 if found >= 3 else 1)
