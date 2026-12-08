"""Fetch source-backed facts for a manually dispatched script-generation run."""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from script_contract import canonical_url, manifest

API_URL = "https://api.tavily.com/search"
GOOD_DOMAINS = [
    "nasa.gov", "noaa.gov", "nih.gov", "cdc.gov", "usgs.gov", "esa.int",
    "who.int", "si.edu", "smithsonianmag.com", "nature.com", "science.org",
    "scientificamerican.com", "nationalgeographic.com", "britannica.com",
    "bbc.com", "livescience.com", "sciencenews.org", "newscientist.com",
    "space.com", "nhm.ac.uk", "amnh.org", "royalsociety.org", "mit.edu",
    "harvard.edu", "stanford.edu", "berkeley.edu", "ox.ac.uk", "cam.ac.uk",
    "wikipedia.org",
]


def search(query, key, domains=None):
    payload = {
        "query": query,
        "search_depth": "basic",
        "max_results": 5,
    }
    if domains:
        payload["include_domains"] = domains
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read(65537)
        if len(body) > 65536:
            raise RuntimeError("Tavily response exceeded 64 KiB")
        data = json.loads(body.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError("Tavily search failed with HTTP %d" % exc.code)
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("Tavily search failed due to a network error")
    if not isinstance(data, dict):
        raise RuntimeError("Tavily returned an invalid response")
    results = []
    seen = set()
    for item in data.get("results", []):
        if not isinstance(item, dict):
            continue
        url = canonical_url(item.get("url", ""))
        content = item.get("content", "")
        if not url or not isinstance(content, str) or not content.strip() or url in seen:
            continue
        seen.add(url)
        results.append((url, content.strip()))
    return results


def main():
    topic = os.environ.get("TOPIC", "").strip()
    key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not topic:
        raise RuntimeError("TOPIC input is empty")
    if not key:
        raise RuntimeError("TAVILY_API_KEY secret is missing")

    results = search(topic, key, GOOD_DOMAINS)
    if len(results) < 2:
        results = search(topic, key)
    if len(results) < 2:
        raise RuntimeError("Research found fewer than two usable source URLs")

    facts = "\n\n".join("Source: %s\n%s" % item for item in results[:5])
    if len(facts) < 300:
        raise RuntimeError("Research results contain fewer than 300 characters of source facts")
    os.makedirs("output", exist_ok=True)
    with open("output/facts.txt", "w", encoding="utf-8") as handle:
        handle.write(facts + "\n")
    evidence = manifest(topic, facts, os.environ.get("NICHE", "general"), os.environ.get("SLOT", "manual"))
    with open("output/research.json.tmp", "w", encoding="utf-8") as handle:
        json.dump(evidence, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.replace("output/research.json.tmp", "output/research.json")
    print("Research complete: %d unique sources; evidence manifest saved" % len(results[:5]))


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        print("FACT_RESEARCH_FAILED: " + str(exc), file=sys.stderr)
        raise SystemExit(1)
