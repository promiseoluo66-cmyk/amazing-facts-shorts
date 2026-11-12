"""Send the finished video and the check-list to Telegram, or report a failed job.
Usage: python3 scripts/telegram_send.py send|fail
Needs TELEGRAM_BOT_TOKEN. TELEGRAM_CHAT_ID is optional: if missing, it is read from the bot's latest message."""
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


if event == "push":
    log.append("Skipped: this was a test run started by a code edit, nothing is sent")
    done()
if not token:
    log.append("TELEGRAM_BOT_TOKEN secret is missing, nothing sent")
    done()
if not chat:
    res = api("getUpdates", {"limit": 50})
    for u in reversed(res.get("result", [])):
        m = u.get("message") or u.get("channel_post") or {}
        if m.get("chat", {}).get("id"):
            chat = str(m["chat"]["id"])
            break
    if not chat:
        log.append("No chat found. Open your bot in Telegram, send it any message, then run again. (%s)" %
                   res.get("description", "no messages yet"))
        done()
    log.append("Chat found from the bot's latest message")

if mode == "fail":
    res = api("sendMessage", {"chat_id": chat, "text": "Video job %s failed.\nDetails: %s" % (job, run_url)})
    log.append("Failure notice sent" if res.get("ok") else "Failure notice not sent: %s" % res.get("description"))
    done()

try:
    script = json.load(open("output/script.json"))
except Exception:
    script = {}
title = script.get("title", "New video")
caption = ("%s\n\n%s\n\n%s" % (title, script.get("hook", ""), " ".join(script.get("hashtags", []))))[:1000]
if not os.path.exists("output/video/final.mp4"):
    log.append("No video file found, nothing sent")
    done()
r = subprocess.run(["curl", "-sS", "-m", "600", "--form-string", "chat_id=" + chat, "-F", "video=@output/video/final.mp4",
                    "--form-string", "caption=" + caption, "--form-string", "supports_streaming=true",
                    "--form-string", "width=1080", "--form-string", "height=1920",
                    "https://api.telegram.org/bot%s/sendVideo" % token], capture_output=True, text=True)
try:
    res = json.loads(r.stdout)
except Exception:
    res = {"ok": False, "description": "no readable reply from Telegram"}
if not res.get("ok"):
    log.append("Video not sent: %s" % res.get("description"))
    done()
log.append("Video sent")

lines = ["Job " + job, "", "SCRIPT", script.get("narration", ""), "", "CHECK THESE BEFORE POSTING"]
lines += ["- " + str(c) for c in script.get("claims_to_verify", [])]
lines += ["", "SOURCES THE SCRIPT USED"] + ["- " + str(s) for s in script.get("used_sources", [])]
lines += ["", "DESCRIPTION CREDITS", read("output/video/credits.txt")]
text = "\n".join(lines)
if len(text) > 3900:
    text = text[:3900] + "\n..."
res = api("sendMessage", {"chat_id": chat, "text": text, "disable_web_page_preview": True})
log.append("Check-list sent" if res.get("ok") else "Check-list not sent: %s" % res.get("description"))
done(True)
