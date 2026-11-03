"""Step 6: output/script.json -> output/footage/footage.json (one Pixabay clip per visual phrase)."""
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
terms = script["visual_terms"]


def search(q):
    url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
        {"key": key, "q": q, "per_page": 20, "safesearch": "true"})
    r = subprocess.run(["curl", "-sS", "-m", "60", "-w", "\n%{http_code}", url], capture_output=True, text=True)
    body, _, code = r.stdout.rpartition("\n")
    if code != "200":
        log.append("search '%s' -> HTTP %s %s" % (q, code, body[:150]))
        return []
    return json.loads(body).get("hits", [])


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


used = set()
chosen = []
for term in terms:
    words = term.split()
    queries = [term]
    if len(words) > 2:
        queries.append(" ".join(words[:2]))
    queries.append(words[-1])
    pick, pick_file, pick_size, used_query = None, None, None, None
    for q in queries:
        best_score = -1
        for hit in search(q):
            if hit["id"] in used:
                continue
            size, f = best_file(hit)
            if not f or not (4 <= hit.get("duration", 0) <= 40):
                continue
            portrait = f["height"] > f["width"]
            score = (3 if portrait else 0) + (2 if max(f["width"], f["height"]) >= 1280 else 0) \
                + min(hit.get("views", 0) / 100000.0, 1)
            if score > best_score:
                best_score, pick, pick_file, pick_size = score, hit, f, size
        if pick:
            used_query = q
            break
    if not pick:
        log.append("NO CLIP for: %s" % term)
        chosen.append({"term": term, "found": False})
        continue
    used.add(pick["id"])
    chosen.append({
        "term": term, "found": True, "query_used": used_query,
        "id": pick["id"], "page_url": pick["pageURL"], "creator": pick.get("user"),
        "duration": pick["duration"], "size_label": pick_size,
        "width": pick_file["width"], "height": pick_file["height"],
        "bytes": pick_file.get("size"), "url": pick_file["url"],
    })
    log.append("%s -> clip %s (%s, %dx%d, %ss) via '%s'" % (
        term, pick["id"], pick_size, pick_file["width"], pick_file["height"], pick["duration"], used_query))

json.dump(chosen, open("output/footage/footage.json", "w"), indent=2)
found = sum(1 for c in chosen if c["found"])
log.insert(0, "Clips found: %d of %d" % (found, len(terms)))
finish(0 if found >= 3 else 1)
