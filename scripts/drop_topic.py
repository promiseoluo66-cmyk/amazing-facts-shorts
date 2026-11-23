"""Used when the footage check cannot find fitting clips for a topic.
  python3 scripts/drop_topic.py mark   marks the topic 'No good footage' and tells Telegram
  python3 scripts/drop_topic.py next   starts the next topic (the daily picker), at most 3 drops in a row
The topic and the drop count come from output/pick-context.json, which the daily picker writes.
Runs started by a push (tests) never mark topics, send messages or start new runs."""
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

MAX_DROPS = 3
CHAT = os.environ.get("TELEGRAM_CHAT_ID") or "8056941502"
BOT = os.environ.get("TELEGRAM_BOT_TOKEN", "")

if os.environ.get("EVENT_NAME") == "push":
    print("Test run (push): not marking, not messaging, not starting anything")
    sys.exit(0)


def tell(text):
    if not BOT:
        print("No Telegram token, message not sent")
        return
    data = urllib.parse.urlencode({"chat_id": CHAT, "text": text[:3900]}).encode()
    try:
        urllib.request.urlopen("https://api.telegram.org/bot%s/sendMessage" % BOT, data, timeout=30)
    except Exception as e:
        print("Telegram failed:", e)


def load(path, default):
    try:
        return json.load(open(path))
    except Exception:
        return default


ctx = load("output/pick-context.json", {})
drops = int(ctx.get("drops", 0) or 0)
mode = sys.argv[1] if len(sys.argv) > 1 else "mark"

if mode == "mark":
    drop = load("output/footage/drop.json", {})
    topics = load("data/topics.json", [])
    topic_text = ctx.get("topic") or "(unknown topic)"
    reasons = []
    for s in drop.get("failed_scenes", [])[:3]:
        reasons.append("- \"%s\": %s" % (s.get("sentence", "")[:90], s.get("reason", "")))
    for t in topics:
        if t.get("id") == ctx.get("id"):
            t["status"] = "No good footage"
            t["drop_reason"] = "; ".join(s.get("reason", "") for s in drop.get("failed_scenes", [])[:2])[:300]
    if topics:
        json.dump(topics, open("data/topics.json", "w"), indent=2, ensure_ascii=False)
        open("data/topics.json", "a").write("\n")
    if drops + 1 >= MAX_DROPS:
        tail = "This was drop %d of %d, so I am stopping for this slot." % (drops + 1, MAX_DROPS)
    else:
        tail = "Starting the next topic (drop %d of %d)." % (drops + 1, MAX_DROPS)
    tell("Topic dropped: %s\nNo fitting footage was found, even after improved searches:\n%s\n%s" % (
        topic_text, "\n".join(reasons) or "(no details)", tail))
    print("Topic marked 'No good footage':", topic_text)
elif mode == "next":
    if drops + 1 >= MAX_DROPS:
        print("Drop limit reached, not starting another topic")
        sys.exit(0)
    command = ["gh", "workflow", "run", "daily.yml", "--ref", "main", "-f", "drops=%d" % (drops + 1)]
    if os.environ.get("SKIP_GROQ_CLIP_CHECK", "").strip() == "1":
        command.extend(["-f", "visual_check=skip_for_one_trial"])
    r = subprocess.run(command, capture_output=True, text=True)
    if r.returncode != 0:
        tell("Could not start the next topic after a drop: %s" % r.stderr.strip()[-300:])
        sys.exit(1)
    print("Started the next topic, drops so far: %d" % (drops + 1))
