"""Reads the channel's numbers (read-only) and writes data/analytics/latest.json, summary.md and status.txt.

Uses a Google refresh token with two read-only scopes (YouTube Analytics and YouTube Data).
It cannot post, edit or delete anything on the channel.
"""
import datetime
import glob
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

CHAT = os.environ.get("TELEGRAM_CHAT_ID") or "8056941502"
BOT = os.environ.get("TELEGRAM_BOT_TOKEN", "")
EVENT = os.environ.get("EVENT_NAME", "")
os.makedirs("data/analytics", exist_ok=True)


def tell(text):
    if not BOT:
        print("No Telegram token, message not sent")
        return
    data = urllib.parse.urlencode({"chat_id": CHAT, "text": text[:3900]}).encode()
    try:
        urllib.request.urlopen("https://api.telegram.org/bot%s/sendMessage" % BOT, data, timeout=30)
    except Exception as e:  # never let a Telegram problem hide the real result
        print("Telegram failed:", e)


def die(msg):
    print(msg)
    open("data/analytics/status.txt", "w").write(msg + "\n")
    tell("Analytics failed: " + msg)
    sys.exit(1)


def get_token():
    for name in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN"):
        if not os.environ.get(name):
            die("Secret %s is missing in the repo." % name)
    body = urllib.parse.urlencode({
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["GOOGLE_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }).encode()
    try:
        r = urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", body), timeout=30)
        return json.load(r)["access_token"]
    except urllib.error.HTTPError as e:
        txt = e.read().decode()[:300]
        if "invalid_grant" in txt:
            die("Google sign-in has expired (Testing mode lasts 7 days). Redo the sign-in in the OAuth Playground "
                "and save the new token as the secret GOOGLE_REFRESH_TOKEN. Detail: " + txt)
        die("Token exchange failed: HTTP %s %s" % (e.code, txt))


ACCESS = get_token()


def get(url, params):
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params),
                                 headers={"Authorization": "Bearer " + ACCESS})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        die("HTTP %s from %s: %s" % (e.code, url.split("/")[-1], e.read().decode()[:400]))


def safe_report(params):
    req = urllib.request.Request(
        "https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode(params),
        headers={"Authorization": "Bearer " + ACCESS})
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        print("Optional analytics report unavailable: HTTP %s" % exc.code)
        return {}
    except Exception as exc:
        print("Optional analytics report unavailable: %s" % type(exc).__name__)
        return {}


def period_metrics(days, end_date):
    start_date = (datetime.date.fromisoformat(end_date) - datetime.timedelta(days=days - 1)).isoformat()
    metrics = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained"
    base = {"ids": "channel==MINE", "startDate": start_date, "endDate": end_date, "metrics": metrics}
    totals = safe_report(base)
    totals_map = {}
    headers = [h.get("name") for h in totals.get("columnHeaders", [])]
    if totals.get("rows"):
        totals_map = dict(zip(headers, totals["rows"][0]))
    videos_report = safe_report(dict(base, dimensions="video", sort="-views", maxResults="50"))
    video_headers = [h.get("name") for h in videos_report.get("columnHeaders", [])]
    rows = []
    for row in videos_report.get("rows", []):
        item = dict(zip(video_headers, row))
        rows.append({
            "video_id": item.get("video"),
            "views": item.get("views"),
            "estimatedMinutesWatched": item.get("estimatedMinutesWatched"),
            "averageViewDuration": item.get("averageViewDuration"),
            "averageViewPercentage": item.get("averageViewPercentage"),
            "subscribersGained": item.get("subscribersGained"),
        })
    result = {"available": bool(totals_map), "start_date": start_date, "end_date": end_date, "videos": rows}
    for key in ("views", "estimatedMinutesWatched", "averageViewDuration", "averageViewPercentage", "subscribersGained"):
        result[key] = totals_map.get(key)
    return result


# ---- channel and its uploads
ch = get("https://www.googleapis.com/youtube/v3/channels",
         {"part": "snippet,statistics,contentDetails", "mine": "true"})
if not ch.get("items"):
    die("No channel found for this Google account.")
c = ch["items"][0]
uploads = c["contentDetails"]["relatedPlaylists"]["uploads"]
channel = {
    "title": c["snippet"]["title"],
    "subscribers": c["statistics"].get("subscriberCount"),
    "total_views": c["statistics"].get("viewCount"),
    "video_count": c["statistics"].get("videoCount"),
}

ids, page = [], None
for _ in range(3):  # up to 150 recent videos
    params = {"part": "contentDetails", "playlistId": uploads, "maxResults": "50"}
    if page:
        params["pageToken"] = page
    pl = get("https://www.googleapis.com/youtube/v3/playlistItems", params)
    ids += [i["contentDetails"]["videoId"] for i in pl.get("items", [])]
    page = pl.get("nextPageToken")
    if not page:
        break

videos = {}
for i in range(0, len(ids), 50):
    vs = get("https://www.googleapis.com/youtube/v3/videos",
             {"part": "snippet,statistics,contentDetails,status", "id": ",".join(ids[i:i + 50])})
    for v in vs.get("items", []):
        st = v.get("statistics", {})
        videos[v["id"]] = {
            "id": v["id"], "title": v["snippet"]["title"], "published": v["snippet"]["publishedAt"],
            "duration": v["contentDetails"]["duration"],
            "views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)),
            "comments": int(st.get("commentCount", 0)),
        }

# ---- watch-time numbers per video from the Analytics API
# Use the last fully processed YouTube Analytics dates; recent data may lag by 48–72 hours.
today = datetime.date.today()
period_end = (today - datetime.timedelta(days=2)).isoformat()
periods = {
    "end_date": period_end,
    "last_7_days": period_metrics(7, period_end),
    "last_28_days": period_metrics(28, period_end),
}
start = (today - datetime.timedelta(days=365)).isoformat()
if videos:
    rep = get("https://youtubeanalytics.googleapis.com/v2/reports", {
        "ids": "channel==MINE", "startDate": start, "endDate": today.isoformat(),
        "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
        "dimensions": "video", "sort": "-views", "maxResults": "200"})
    names = [h["name"] for h in rep.get("columnHeaders", [])]
    for row in rep.get("rows", []):
        rec = dict(zip(names, row))
        v = videos.get(rec.get("video"))
        if v:
            v["minutes_watched"] = rec.get("estimatedMinutesWatched")
            v["avg_view_seconds"] = rec.get("averageViewDuration")
            v["avg_view_percent"] = rec.get("averageViewPercentage")
            v["subs_gained"] = rec.get("subscribersGained")

# ---- match to our jobs by title (best effort; titles may have been edited by hand)
def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

job_titles = {}
for p in glob.glob("output/jobs/*/script.json"):
    try:
        job_titles[norm(json.load(open(p)).get("title", ""))] = p.split("/")[2]
    except Exception:
        pass
for v in videos.values():
    n = norm(v["title"])
    v["job"] = next((j for t, j in job_titles.items() if t and (t == n or t in n or n in t)), None)

out = {"generated": datetime.datetime.utcnow().isoformat() + "Z", "channel": channel, "periods": periods,
       "videos": sorted(videos.values(), key=lambda v: v["published"], reverse=True)}
json.dump(out, open("data/analytics/latest.json", "w"), indent=1)

# ---- plain summary
lines = ["Channel: %s, %s subscribers, %s views in total, %s videos." % (
    channel["title"], channel["subscribers"], channel["total_views"], channel["video_count"])]
two_days_ago = (datetime.datetime.utcnow() - datetime.timedelta(days=2)).isoformat()
ranked = [v for v in videos.values() if v.get("avg_view_percent") is not None and v["published"] < two_days_ago]
if not videos:
    lines.append("No videos on the channel yet.")
elif not ranked:
    lines.append("Videos exist, but none is older than 2 days with watch data yet. YouTube reports lag by about 2 days.")
else:
    ranked.sort(key=lambda v: float(v["avg_view_percent"]), reverse=True)

    def fmt(v):
        return "- %s: %d views, %.0f%% watched on average, %s subscribers gained" % (
            v["title"], v["views"], float(v["avg_view_percent"]), v.get("subs_gained", 0))
    lines.append("Best held attention (average % watched):")
    lines += [fmt(v) for v in ranked[:3]]
    if len(ranked) > 3:
        lines.append("Weakest:")
        lines += [fmt(v) for v in ranked[-3:]]
for label, key in (("Last 7 days", "last_7_days"), ("Last 28 days", "last_28_days")):
    p = periods.get(key, {})
    if p.get("available"):
        lines.append("%s through %s: %s views, %s watch minutes, %s subscribers gained." % (
            label, period_end, p.get("views", "unavailable"),
            p.get("estimatedMinutesWatched", "unavailable"),
            p.get("subscribersGained", "unavailable")))
    else:
        lines.append("%s: unavailable from YouTube Analytics." % label)
summary = "\n".join(lines)
open("data/analytics/summary.md", "w").write(summary + "\n")
open("data/analytics/status.txt", "w").write("OK %s\n" % out["generated"])
print(summary)
if EVENT == "schedule":
    tell("📊 DAILY CHANNEL REPORT\n" + summary)
    if today.weekday() == 5:
        weekly = periods.get("last_7_days", {})
        title_by_id = {v["id"]: v["title"] for v in videos.values()}
        ranked_week = sorted(weekly.get("videos", []), key=lambda v: float(v.get("views") or 0), reverse=True)
        report = ["🏆 WEEKLY VIDEO PERFORMANCE", "Processed date range: %s to %s" % (
            weekly.get("start_date", "?"), weekly.get("end_date", "?"))]
        report.append("Top videos by views:")
        for item in ranked_week[:3]:
            report.append("- %s — %s views" % (
                title_by_id.get(item.get("video_id"), item.get("video_id", "Unknown")),
                item.get("views", "unavailable")))
        retained = [v for v in ranked_week if v.get("averageViewPercentage") is not None]
        retained.sort(key=lambda v: float(v.get("averageViewPercentage") or 0), reverse=True)
        report.append("Strongest average view percentage:")
        report += ["- %s — %s%%" % (title_by_id.get(v.get("video_id"), v.get("video_id", "Unknown")),
                                    v.get("averageViewPercentage")) for v in retained[:3]]
        if retained:
            report.append("Lowest average view percentage:")
            report += ["- %s — %s%%" % (title_by_id.get(v.get("video_id"), v.get("video_id", "Unknown")),
                                        v.get("averageViewPercentage")) for v in retained[-3:]]
        else:
            report.append("Retention ranking: unavailable from YouTube Analytics.")
        tell("\n".join(report))
else:
    tell("✅ Analytics refreshed.\n" + summary)
