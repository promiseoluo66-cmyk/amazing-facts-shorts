"""Upload the rendered Short after the approval workflow has persisted its lock."""
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

VIDEO = os.environ.get("YOUTUBE_VIDEO_PATH", "output/video/final.mp4")
PRIVACY = os.environ.get("YOUTUBE_PRIVACY_STATUS", "private")
if PRIVACY != "private":
    print("Refusing upload unless the approved workflow explicitly sets private visibility.")
    sys.exit(1)

def fail(message):
    print("YOUTUBE UPLOAD FAILED: " + message)
    os.makedirs("output/youtube", exist_ok=True)
    open("output/youtube/upload-status.txt", "w").write("FAILED: " + message + "\n")
    sys.exit(1)

for key in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN"):
    if not os.environ.get(key):
        fail("Missing GitHub Actions secret: " + key)

if not os.path.isfile(VIDEO):
    fail("Video file not found: " + VIDEO)

# Prevent a retry from uploading the exact same rendered file twice.
digest = hashlib.sha256()
with open(VIDEO, "rb") as video_file:
    for chunk in iter(lambda: video_file.read(1024 * 1024), b""):
        digest.update(chunk)
video_hash = digest.hexdigest()
history_path = "data/youtube/uploaded_hashes.json"
os.makedirs("data/youtube", exist_ok=True)
try:
    history = json.load(open(history_path, encoding="utf-8"))
except Exception:
    history = {}
if video_hash in history:
    old = history[video_hash]
    duplicate_id = str(old.get("video_id", ""))
    if not duplicate_id:
        fail("Duplicate hash record has no video ID; refusing another upload.")
    duplicate_record = {
        "video_id": duplicate_id,
        "title": str(old.get("title", "Previously uploaded video")),
        "privacy_status": str(old.get("privacy_status", "private")),
        "url": "https://www.youtube.com/watch?v=" + duplicate_id,
        "duplicate_skipped": True,
    }
    os.makedirs("output/youtube", exist_ok=True)
    json.dump(duplicate_record, open("output/youtube/latest-upload.json", "w"), indent=2)
    open("output/youtube/upload-status.txt", "w").write(
        "OK DUPLICATE " + duplicate_record["privacy_status"].upper() + " " + duplicate_id + "\n")
    print("YOUTUBE_UPLOAD_SKIPPED_DUPLICATE")
    print("Already uploaded as: " + duplicate_id)
    print("URL: " + duplicate_record["url"])
    sys.exit(0)

body = urllib.parse.urlencode({
    "client_id": os.environ["GOOGLE_CLIENT_ID"],
    "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
    "refresh_token": os.environ["GOOGLE_REFRESH_TOKEN"],
    "grant_type": "refresh_token",
}).encode()
try:
    req = urllib.request.Request("https://oauth2.googleapis.com/token", body)
    token_data = json.load(urllib.request.urlopen(req, timeout=30))
    access = token_data["access_token"]
except urllib.error.HTTPError as exc:
    fail("Google token exchange HTTP %s: %s" % (exc.code, exc.read().decode()[:500]))
except Exception as exc:
    fail("Google token exchange error: " + str(exc))

try:
    script = json.load(open("output/script.json", encoding="utf-8"))
except Exception:
    script = {}
title = str(script.get("title") or "Amazing Facts Explained")[:100]
description = str(script.get("description") or "")
credits = "output/video/credits.txt"
if os.path.isfile(credits):
    description += "\n\n" + open(credits, encoding="utf-8").read()
description = description[:5000]
metadata = {
    "snippet": {
        "title": title,
        "description": description,
        "categoryId": "27",
        "tags": ["facts", "amazing facts", "shorts", "education"],
    },
    "status": {
        "privacyStatus": PRIVACY,
        "selfDeclaredMadeForKids": False,
    },
}
init = urllib.request.Request(
    "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
    data=json.dumps(metadata).encode(),
    headers={
        "Authorization": "Bearer " + access,
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": "video/mp4",
        "X-Upload-Content-Length": str(os.path.getsize(VIDEO)),
    },
    method="POST",
)
try:
    response = urllib.request.urlopen(init, timeout=60)
    upload_url = response.headers.get("Location")
    if not upload_url:
        fail("Google did not return a resumable upload URL.")
    with open(VIDEO, "rb") as f:
        video_bytes = f.read()
    put = urllib.request.Request(
        upload_url, data=video_bytes,
        headers={"Content-Type": "video/mp4", "Content-Length": str(len(video_bytes))},
        method="PUT",
    )
    result = json.load(urllib.request.urlopen(put, timeout=600))
except urllib.error.HTTPError as exc:
    fail("YouTube upload HTTP %s: %s" % (exc.code, exc.read().decode()[:1000]))
except Exception as exc:
    fail("YouTube upload error: " + str(exc))

video_id = result.get("id")
if not video_id:
    fail("Upload response did not contain a video ID.")
os.makedirs("output/youtube", exist_ok=True)
record = {"video_id": video_id, "title": title, "privacy_status": PRIVACY,
          "url": "https://www.youtube.com/watch?v=" + video_id}
json.dump(record, open("output/youtube/latest-upload.json", "w"), indent=2)
history[video_hash] = {"video_id": video_id, "title": title, "privacy_status": PRIVACY}
json.dump(history, open(history_path, "w"), indent=2)
open("output/youtube/upload-status.txt", "w").write("OK " + PRIVACY.upper() + " " + video_id + "\n")
print("YOUTUBE_UPLOAD_OK")
print("Video ID: " + video_id)
print("Privacy: " + PRIVACY.upper())
print("URL: " + record["url"])
