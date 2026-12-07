"""Send the finished video and the check-list to Telegram, or report a failed job.
Usage: python3 scripts/telegram_send.py send|fail
Needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID. The chat ID is explicit so this sender never polls getUpdates or conflicts with a configured webhook.
The video is sent as a playable video with two buttons (APPROVE and REJECT) attached to the same message.
If the video cannot be sent, a failure message says so (nothing is dropped silently)."""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
job = os.environ.get("JOB_ID", "unknown")
event = os.environ.get("EVENT_NAME", "")
run_url = os.environ.get("RUN_URL", "")
mode = sys.argv[1] if len(sys.argv) > 1 else "send"
out_dir = "output/jobs/" + job
os.makedirs(out_dir, exist_ok=True)
log = []


def done(delivered=False):
    open(out_dir + "/delivery-status.txt", "w").write("\n".join(log) + "\n")
    if delivered:
        open(out_dir + "/delivered", "w").write("yes\n")
    print("\n".join(log))
    sys.exit(0)


def api(method, payload):
    req = urllib.request.Request("https://api.telegram.org/bot%s/%s" % (token, method),
                                 data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except Exception:
            return {"ok": False, "description": "HTTP %s" % e.code}
    except Exception as e:
        return {"ok": False, "description": type(e).__name__}


def read(path, default=""):
    try:
        return open(path).read().strip()
    except Exception:
        return default


def alert(text):
    """Tell the owner something went wrong with this job, so a video is never dropped silently."""
    message = "Video job %s needs your attention.\n\n%s" % (job, text)
    if run_url:
        message += "\n\nGitHub run: " + run_url
    res = api("sendMessage", {"chat_id": chat, "text": message[:3900]})
    log.append("Alert sent" if res.get("ok") else "Alert not sent: %s" % res.get("description"))


def factcheck_text():
    try:
        fc = json.load(open("output/factcheck.json"))
    except Exception:
        return "Auto fact-check: no result file."
    if not fc.get("ran"):
        return "Auto fact-check did not run: %s" % fc.get("reason", "unknown reason")
    lines = ["%d of %d sentences are supported by the sources." % (fc["supported"], fc["total"])]
    flagged = [i for i in fc["items"] if i["verdict"] in ("partly", "unsupported", "unchecked")]
    if flagged:
        lines.append("Look closely at these:")
        for i in flagged:
            lines.append("- Sentence %d (%s): %s" % (i["n"], i["verdict"], i["sentence"]))
            if i.get("note"):
                lines.append("  Why: %s" % i["note"])
    else:
        lines.append("Nothing was flagged. Still skim the claims below before you post.")
    return "\n".join(lines)


def quality():
    """Returns (needs_review, text) from the video quality gate."""
    try:
        q = json.load(open("output/quality.json"))
    except Exception:
        return False, "Video quality check: no result."
    review = q.get("verdict") == "review"
    lines = ["NEEDS REVIEW. Problems found:" if review else "Passed."]
    lines += ["- " + r for r in q.get("reasons", [])]
    v = q.get("vision") or {}
    if v.get("overall"):
        lines.append("Frame check (%s): %s" % (v.get("_model", "visual checker"), v["overall"]))
    lines += ["(" + n + ")" for n in q.get("notes", [])]
    retried = read("output/quality-retried.txt")
    if retried:
        lines.append(retried)
    return review, "\n".join(lines)


if event == "push":
    log.append("Skipped: this was a test run started by a code edit, nothing is sent")
    done()
if not token:
    log.append("TELEGRAM_BOT_TOKEN secret is missing, nothing sent")
    done()
if not chat:
    log.append("TELEGRAM_CHAT_ID secret is missing; set it in GitHub repository Settings > Secrets and variables > Actions. No Telegram API request was made.")
    done()

if mode == "fail":
    # Report only this run's fresh failure details; never label the Groq path as Gemini.
    footage_detail = read("output/footage/footage-status.txt")
    detail = (footage_detail
              or read("output/video/render-status.txt")
              or read("output/factcheck-status.txt")
              or read("output/script-status.txt")
              or read("output/pick-status.txt"))
    try:
        quality_report = json.load(open("output/quality.json", encoding="utf-8"))
    except Exception:
        quality_report = {}
    diagnostic = quality_report.get("diagnostic") or {}
    if diagnostic:
        detail = (detail + "\\n\\nRenderer diagnostic:\\n" +
                  json.dumps(diagnostic, ensure_ascii=False, indent=2)) if detail else (
                  "Renderer diagnostic:\\n" + json.dumps(diagnostic, ensure_ascii=False, indent=2))
    message = "Video job %s failed." % job
    if footage_detail:
        if "Groq vision preflight failed" in footage_detail:
            message += "\n\nFailed stage: Groq vision model access preflight"
        else:
            message += "\n\nFailed stage: Pixabay footage selection / Groq vision clip check"
    if detail:
        message += "\n\nFailure detail:\n" + detail[:2500]
    if run_url:
        message += "\n\nGitHub run: " + run_url
    res = api("sendMessage", {"chat_id": chat, "text": message[:3900]})
    log.append("Failure notice sent" if res.get("ok") else "Failure notice not sent: %s" % res.get("description"))
    done()

try:
    script = json.load(open("output/script.json"))
except Exception:
    script = {}
needs_review, quality_msg = quality()
title = str(script.get("title", "New video"))
try:
    duration = (json.load(open("output/quality.json")).get("technical") or {}).get("duration")
except Exception:
    duration = None
description = str(script.get("description") or "")
run_id = os.environ.get("GITHUB_RUN_ID", "").strip()
if not run_id.isdigit():
    log.append("Missing GitHub run ID; approval buttons were not attached")
    alert("The video was built but the approval buttons could not be attached (missing run ID).")
    done()


def callback(action):
    value = "af:%s:%s:%s" % (action, job, run_id)
    if len(value.encode("utf-8")) > 64:
        raise ValueError("Telegram approval callback exceeds 64 bytes")
    return value


try:
    # two buttons only, on the same message as the playable video
    keyboard = {"inline_keyboard": [
        [{"text": "\u2705 APPROVE", "callback_data": callback("approve")},
         {"text": "\u274c REJECT", "callback_data": callback("reject")}]
    ]}
except ValueError as exc:
    log.append(str(exc))
    alert("The video was built but the approval buttons could not be created: %s" % exc)
    done()
caption = ("READY FOR YOUR APPROVAL\n%s\nDuration: %s seconds\n%s\n\n%s\n\n%s" % (
    title, duration if duration is not None else "unavailable", script.get("hook", ""),
    description[:250], " ".join(script.get("hashtags", []))))[:1000]
if not os.path.exists("output/video/final.mp4"):
    log.append("No video file found, nothing sent")
    alert("The job finished but there is no video file to send.")
    done()
r = subprocess.run(["curl", "-sS", "-m", "600", "--form-string", "chat_id=" + chat, "-F", "video=@output/video/final.mp4",
                    "--form-string", "caption=" + caption, "--form-string", "supports_streaming=true",
                    "--form-string", "width=1080", "--form-string", "height=1920",
                    "--form-string", "reply_markup=" + json.dumps(keyboard, ensure_ascii=False),
                    "https://api.telegram.org/bot%s/sendVideo" % token], capture_output=True, text=True)
try:
    res = json.loads(r.stdout)
except Exception:
    res = {"ok": False, "description": "no readable reply from Telegram"}
if not res.get("ok"):
    log.append("Video not sent: %s" % res.get("description"))
    alert("The video could not be sent to Telegram: %s\nThe file is kept in the GitHub run artifacts for manual posting." % res.get("description"))
    done()
log.append("Video sent with APPROVE and REJECT buttons")

msg1 = "\n".join(["Job " + job, "", "VIDEO QUALITY CHECK", quality_msg, "", "AUTO FACT-CHECK", factcheck_text(), "", "SCRIPT", script.get("narration", "")])
lines = ["CHECK THESE CLAIMS BEFORE POSTING"]
lines += ["- " + str(c) for c in script.get("claims_to_verify", [])]
lines += ["", "SOURCES THE SCRIPT USED"] + ["- " + str(s) for s in script.get("used_sources", [])]
lines += ["", "DESCRIPTION CREDITS", read("output/video/credits.txt")]
lines += ["", "VIDEO DESCRIPTION", description]
lines += ["", "FOOTAGE SELECTION", read("output/footage/footage-status.txt", "No footage-selection report available.")]
msg2 = "\n".join(lines)
for name, text in (("Quality, fact-check and script", msg1), ("Check-list", msg2)):
    if len(text) > 3900:
        text = text[:3900] + "\n..."
    res = api("sendMessage", {"chat_id": chat, "text": text, "disable_web_page_preview": True})
    log.append("%s %s" % (name, "sent" if res.get("ok") else "not sent: %s" % res.get("description")))
done(True)
