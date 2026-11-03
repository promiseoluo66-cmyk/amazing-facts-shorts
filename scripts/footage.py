"""Step 6: output/script.json -> output/footage/footage.json (one Pixabay clip per scene, checked against clip tags)."""
import json
import os
import subprocess
import sys
import urllib.parse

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

cache = {}


def search(q):
    if q in cache:
        return cache[q]
    url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
        {"key": key, "q": q, "per_page": 30, "safesearch": "true"})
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


def tag_match(hit, word):
    if not word:
        return True
    w = word.lower().strip()
    if w.endswith("s") and len(w) > 3:
        w = w[:-1]
    return w in (hit.get("tags") or "").lower()


used = set()


def pick(query, must):
    best, best_score = None, -1
    for hit in search(query):
        if hit["id"] in used:
            continue
        if must and not tag_match(hit, must):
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


chosen = []
for i, sc in enumerate(scenes):
    visual = (sc.get("visual") or "").strip()
    fb = (sc.get("fallback") or "").strip()
    main = visual.split()[0] if visual else ""
    # each attempt: (search query, word that must appear in the clip's tags, label)
    attempts = [(visual, main, "phrase+tag")]
    if len(visual.split()) > 1:
        attempts.append((main, main, "main word+tag"))
    if fb:
        attempts.append((fb, fb, "fallback+tag"))
    attempts.append((visual, "", "phrase, no tag check"))
    got, how = None, None
    for q, must, label in attempts:
        got = pick(q, must)
        if got:
            how = "%s '%s'" % (label, q)
            break
    if not got:
        log.append("scene %d: NO CLIP for '%s'" % (i, visual))
        chosen.append({"scene": i, "term": visual, "found": False})
        continue
    hit, size, f = got
    used.add(hit["id"])
    chosen.append({
        "scene": i, "term": visual, "found": True, "matched_by": how,
        "tag_checked": not how.startswith("phrase, no tag"),
        "id": hit["id"], "tags": hit.get("tags"), "page_url": hit["pageURL"], "creator": hit.get("user"),
        "duration": hit["duration"], "size_label": size,
        "width": f["width"], "height": f["height"], "bytes": f.get("size"), "url": f["url"],
    })
    log.append("scene %d '%s' -> clip %s (%dx%d, %ss) via %s | tags: %s" % (
        i, visual, hit["id"], f["width"], f["height"], hit["duration"], how, hit.get("tags")))

json.dump(chosen, open("output/footage/footage.json", "w"), indent=2)
found = sum(1 for c in chosen if c["found"])
checked = sum(1 for c in chosen if c.get("tag_checked"))
log.insert(0, "Clips found: %d of %d scenes (%d passed the tag check)" % (found, len(scenes), checked))
finish(0 if found >= 3 else 1)
