"""Respond to owner-verified Telegram control-menu actions dispatched by Make."""
import datetime
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BOT = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
GH_TOKEN = os.environ.get("GH_TOKEN", "").strip()
REPO = os.environ.get("GITHUB_REPOSITORY", "promiseoluo66-cmyk/amazing-facts-shorts")
ACTION = os.environ.get("BOT_ACTION", "help").strip().lower()
REQUESTER = os.environ.get("REQUESTER_ID", "").strip()
VIDEO_ID = os.environ.get("VIDEO_ID", "").strip()
ANALYTICS = Path("data/analytics/latest.json")
CONTROL = Path("data/bot-control.json")

def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def telegram(method, payload):
    if not BOT:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    request = urllib.request.Request(
        "https://api.telegram.org/bot%s/%s" % (BOT, method),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        result = json.load(response)
    if not result.get("ok"):
        raise RuntimeError("Telegram API did not accept the message")
    return result.get("result", {})

def send(message, markup=None):
    if not CHAT:
        raise RuntimeError("TELEGRAM_CHAT_ID is not configured")
    payload = {"chat_id": CHAT, "text": message[:3900], "disable_web_page_preview": True}
    if markup:
        payload["reply_markup"] = markup
    telegram("sendMessage", payload)

def menu():
    keyboard = [
        [{"text": "📊 CHANNEL STATISTICS", "callback_data": "afm:stats"},
         {"text": "🎬 LATEST VIDEOS", "callback_data": "afm:latest"}],
        [{"text": "📈 VIDEO PERFORMANCE", "callback_data": "afm:performance"},
         {"text": "⚙️ PIPELINE STATUS", "callback_data": "afm:pipeline"}],
        [{"text": "⏳ PENDING APPROVALS", "callback_data": "afm:pending"},
         {"text": "🔄 REFRESH STATISTICS", "callback_data": "afm:refresh"}],
        [{"text": "⏸️ PAUSE AUTOMATION", "callback_data": "afm:pause"},
         {"text": "▶️ RESUME AUTOMATION", "callback_data": "afm:resume"}],
        [{"text": "❓ HELP", "callback_data": "afm:help"}],
    ]
    send("🎬 AMAZING FACTS CONTROL CENTRE\nChoose what you want to manage:", {"inline_keyboard": keyboard})

def load_analytics():
    if not ANALYTICS.is_file():
        return None
    try:
        return json.loads(ANALYTICS.read_text(encoding="utf-8"))
    except Exception:
        return None

def fmt_num(value):
    if value is None:
        return "unavailable"
    try:
        return format(int(value), ",")
    except Exception:
        return str(value)

def period_line(periods, name, label):
    item = periods.get(name) or {}
    if not item.get("available"):
        return "%s: unavailable" % label
    return ("%s: %s views | %s watch minutes | %s average view seconds | %s%% average viewed | %s subscribers gained" % (
        label, fmt_num(item.get("views")), fmt_num(item.get("estimatedMinutesWatched")),
        fmt_num(item.get("averageViewDuration")), item.get("averageViewPercentage", "unavailable"),
        fmt_num(item.get("subscribersGained"))))

def stats():
    data = load_analytics()
    if not data:
        send("📊 Channel statistics are not available yet. Press REFRESH STATISTICS and try again after the analytics run finishes.")
        return
    channel = data.get("channel", {})
    periods = data.get("periods", {})
    end = periods.get("end_date", "latest processed date")
    msg = [
        "📊 CHANNEL STATISTICS",
        "Channel: %s" % channel.get("title", "unavailable"),
        "Subscribers (lifetime): %s" % fmt_num(channel.get("subscribers")),
        "Total views (lifetime): %s" % fmt_num(channel.get("total_views")),
        "Published videos (lifetime): %s" % fmt_num(channel.get("video_count")),
        "",
        "PERIOD METRICS (YouTube's latest processed data through %s)" % end,
        period_line(periods, "last_7_days", "Last 7 days"),
        period_line(periods, "last_28_days", "Last 28 days"),
        "",
        "Last refreshed: %s" % data.get("generated", "unknown"),
        "Note: YouTube Analytics can lag by about 48–72 hours.",
    ]
    send("\n".join(msg))

def latest():
    data = load_analytics()
    if not data:
        send("Latest-video statistics are not available yet. Please refresh analytics.")
        return
    videos = data.get("videos", [])[:7]
    if not videos:
        send("No channel videos were returned by YouTube yet.")
        return
    lines = ["🎬 LATEST VIDEOS"]
    keyboard = []
    for i, video in enumerate(videos, 1):
        link = "https://www.youtube.com/watch?v=" + str(video.get("id", ""))
        lines.append("%d. %s\nViews: %s | Likes: %s | Comments: %s\nWatch time (minutes): %s | Avg view: %s sec | Avg viewed: %s%% | Subscribers gained: %s\nPublished: %s\n%s" % (
            i, video.get("title", "Untitled"), fmt_num(video.get("views")),
            fmt_num(video.get("likes")), fmt_num(video.get("comments")),
            fmt_num(video.get("minutes_watched")), fmt_num(video.get("avg_view_seconds")),
            video.get("avg_view_percent", "unavailable"), fmt_num(video.get("subs_gained")),
            video.get("published", "unavailable")[:10], link))
        lines[-1] += "\nVisibility: " + str(video.get("privacy_status", "unavailable"))
        video_id = str(video.get("id", ""))
        if video_id:
            keyboard.append([{"text": "Details: " + str(video.get("title", "Video"))[:35],
                              "callback_data": "afm:video:" + video_id}])
    send("\n\n".join(lines), {"inline_keyboard": keyboard} if keyboard else None)

def performance():
    data = load_analytics()
    if not data:
        send("Video performance is not available yet. Please refresh analytics.")
        return
    videos = data.get("videos", [])
    if not videos:
        send("No video performance records are available.")
        return
    by_likes = sorted(videos, key=lambda v: int(v.get("likes", 0)), reverse=True)
    by_views = sorted(videos, key=lambda v: int(v.get("views", 0)), reverse=True)
    with_retention = [v for v in videos if v.get("avg_view_percent") is not None]
    by_retention = sorted(with_retention, key=lambda v: float(v.get("avg_view_percent", 0)), reverse=True)
    week = (data.get("periods") or {}).get("last_7_days") or {}
    week_rows = week.get("videos") or []
    names = {v.get("id"): v.get("title") for v in videos}
    lines = ["📈 VIDEO PERFORMANCE"]
    if week.get("available") and week_rows:
        week_views = sorted(week_rows, key=lambda v: float(v.get("views") or 0), reverse=True)
        lines.append("🏆 Most viewed in the latest processed 7-day period:")
        lines += ["- %s — %s views" % (names.get(v.get("video_id"), v.get("video_id", "Unknown")), fmt_num(v.get("views"))) for v in week_views[:3]]
        week_retention = [v for v in week_rows if v.get("averageViewPercentage") is not None]
        week_retention.sort(key=lambda v: float(v.get("averageViewPercentage") or 0), reverse=True)
        lines.append("\n⏱️ Strongest average viewed percentage (7-day period):")
        lines += ["- %s — %s%%" % (names.get(v.get("video_id"), v.get("video_id", "Unknown")), v.get("averageViewPercentage")) for v in week_retention[:3]]
        lines.append("\nLowest average viewed percentage:")
        lines += ["- %s — %s%%" % (names.get(v.get("video_id"), v.get("video_id", "Unknown")), v.get("averageViewPercentage")) for v in week_retention[-3:]]
    else:
        lines.append("7-day per-video analytics are unavailable right now.")
    lines.append("\n❤️ Most liked (current lifetime counts):")
    lines += ["- %s — %s likes" % (v.get("title", "Untitled"), fmt_num(v.get("likes"))) for v in by_likes[:3]]
    lines.append("\n📊 All-time most viewed in the latest video list:")
    lines += ["- %s — %s views" % (v.get("title", "Untitled"), fmt_num(v.get("views"))) for v in by_views[:3]]
    send("\n".join(lines))


def video_detail():
    data = load_analytics()
    if not data:
        send("Video detail data is not available yet.")
        return
    video = next((v for v in data.get("videos", []) if str(v.get("id")) == VIDEO_ID), None)
    if not video:
        send("That video is not in the latest analytics result. Refresh analytics and try again.")
        return
    link = "https://www.youtube.com/watch?v=" + VIDEO_ID
    lines = [
        "🎬 VIDEO DETAILS",
        video.get("title", "Untitled"),
        "Published: %s" % video.get("published", "unavailable"),
        "Visibility: %s" % video.get("privacy_status", "unavailable"),
        "Views: %s" % fmt_num(video.get("views")),
        "Likes: %s" % fmt_num(video.get("likes")),
        "Comments: %s" % fmt_num(video.get("comments")),
        "Watch time: %s minutes" % fmt_num(video.get("minutes_watched")),
        "Average view duration: %s seconds" % fmt_num(video.get("avg_view_seconds")),
        "Average viewed: %s%%" % (video.get("avg_view_percent") if video.get("avg_view_percent") is not None else "unavailable"),
        "Subscribers gained: %s" % fmt_num(video.get("subs_gained")),
        link,
    ]
    send("\n".join(lines))

def gh_request(path, method="GET", body=None):
    if not GH_TOKEN:
        raise RuntimeError("GitHub Actions token is not available to this workflow")
    url = "https://api.github.com/repos/%s/%s" % (REPO, path.lstrip("/"))
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/vnd.github+json", "Authorization": "Bearer " + GH_TOKEN,
               "X-GitHub-Api-Version": "2022-11-28"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            raw = response.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raise RuntimeError("GitHub API returned HTTP %s" % exc.code)

def pipeline():
    workflows = [
        ("daily.yml", "Topic discovery and research"),
        ("script-generator.yml", "Script generation"),
        ("make-video.yml", "Fact-check, voice, footage, rendering, quality and Telegram delivery"),
        ("approve-video.yml", "Owner approval and YouTube upload"),
    ]
    lines = ["⚙️ PIPELINE STATUS"]
    try:
        for filename, label in workflows:
            runs = gh_request("actions/workflows/%s/runs?per_page=1" % filename).get("workflow_runs", [])
            if not runs:
                lines.append("\n%s: no run recorded yet" % label)
                continue
            run = runs[0]
            status = run.get("conclusion") or run.get("status", "unknown")
            lines.append("\n%s: %s" % (label, status))
            lines.append("Run #%s — %s" % (run.get("run_number", "?"), run.get("html_url", "")))
            jobs = gh_request("actions/runs/%s/jobs?per_page=10" % run["id"]).get("jobs", [])
            for job in jobs[:2]:
                for step in job.get("steps", []):
                    result = step.get("conclusion") or step.get("status", "waiting")
                    icon = "✅" if result == "success" else ("❌" if result == "failure" else "⏳")
                    lines.append("%s %s — %s" % (icon, step.get("name", "Step"), result))
        send("\n".join(lines))
    except Exception as exc:
        send("⚙️ Pipeline status could not be retrieved: %s" % str(exc))

def pending():
    folder = Path("data/youtube/approvals")
    records = []
    if folder.is_dir():
        for path in folder.glob("*.json"):
            try:
                item = json.loads(path.read_text(encoding="utf-8"))
                if item.get("status") == "pending":
                    records.append(item)
            except Exception:
                continue
    records.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    if not records:
        send("⏳ No videos are waiting for approval.")
        return
    lines = ["⏳ PENDING VIDEO APPROVALS"]
    keyboard = []
    for item in records[:10]:
        job_id = str(item.get("job_id", ""))
        run_id = str(item.get("source_run_id", ""))
        lines.append("- %s\nJob: %s | Expires: %s" % (
            item.get("title", "Untitled"), job_id, item.get("expires_at", "unknown")[:16]))
        if job_id and run_id:
            keyboard.append([
                {"text": "✅ Approve " + job_id[:16], "callback_data": "af:approve:%s:%s" % (job_id, run_id)},
                {"text": "❌ Reject " + job_id[:16], "callback_data": "af:reject:%s:%s" % (job_id, run_id)}
            ])
    send("\n\n".join(lines), {"inline_keyboard": keyboard} if keyboard else None)

def set_paused(value):
    CONTROL.parent.mkdir(parents=True, exist_ok=True)
    state = {"paused": value, "updated_at": utc_now(), "updated_by": REQUESTER or "verified Telegram listener"}
    CONTROL.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print("Pause state saved locally; confirmation will be sent after the repository commit.")

def refresh():
    gh_request("actions/workflows/analytics.yml/dispatches", "POST", {"ref": "main"})
    send("🔄 YouTube analytics refresh started. The analytics workflow will send a new report when it finishes.")

def help_message():
    send("Use the control-panel buttons to view channel statistics, recent videos, performance, pipeline status and pending approvals. Pause/resume only controls new production starts. Every video still requires your explicit approval before upload.")

def main():
    if not BOT:
        raise SystemExit("TELEGRAM_BOT_TOKEN is missing")
    if ACTION == "menu":
        menu()
    elif ACTION == "stats":
        stats()
    elif ACTION == "latest":
        latest()
    elif ACTION == "performance":
        performance()
    elif ACTION == "video":
        video_detail()
    elif ACTION == "pipeline":
        pipeline()
    elif ACTION == "pending":
        pending()
    elif ACTION == "refresh":
        refresh()
    elif ACTION == "pause":
        set_paused(True)
    elif ACTION == "resume":
        set_paused(False)
    elif ACTION == "pause-confirm":
        send("⏸️ Automation paused. New scheduled production jobs will be held. A job already rendering or uploading will not be forcibly interrupted. Video approval remains required.")
    elif ACTION == "resume-confirm":
        send("▶️ Automation resumed. New scheduled production jobs may start again. Video approval remains required.")
    else:
        help_message()

if __name__ == "__main__":
    main()
