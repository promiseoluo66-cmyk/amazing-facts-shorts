"""Step 7: voice + footage + captions -> output/video/final.mp4 (1080x1920, H.264).
Each scene is cut to the time its sentence is spoken, so the footage matches the narration."""
import json
import os
import subprocess
import sys

W, H, FPS = 1080, 1920, 30
LEAD = 0.08          # a scene's picture starts slightly before its first spoken word
log = []

for d in ("work/clips", "work/scenes", "output/video"):
    os.makedirs(d, exist_ok=True)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        log.append("COMMAND FAILED: %s\n%s" % (" ".join(cmd[:6]), r.stderr.strip()[-600:]))
        save_log()
        sys.exit(1)
    return r


def save_log():
    open("output/video/render-status.txt", "w").write("\n".join(log) + "\n")
    print("\n".join(log))


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(r.stdout.strip())


entries = json.load(open("output/footage/footage.json"))
words = json.load(open("output/voice/words.json"))
script = json.load(open("output/script.json"))
audio = "output/voice/narration.mp3"
if not any(c.get("found") for c in entries):
    log.append("No footage found")
    save_log()
    sys.exit(1)

D = probe(audio) + 0.3

# 1. download clips (one per scene that has one)
for i, c in enumerate(entries):
    if not c.get("found"):
        continue
    path = "work/clips/c%d.mp4" % i
    run(["curl", "-sS", "-L", "-m", "300", "-o", path, c["url"]])
    c["path"] = path
    c["real_dur"] = probe(path)
log.append("Downloaded %d clips" % sum(1 for c in entries if c.get("found")))

# 2. scene windows from the narration timing
n = len(entries)
scenes = script.get("scenes")
starts = None
if scenes and len(scenes) == n and words:
    counts = [max(len(s["text"].split()), 1) for s in scenes]
    total, nw = sum(counts), len(words)
    if total != nw:
        log.append("Scene words (%d) differ from timed words (%d); scaling" % (total, nw))
    cum, bounds = 0, []
    for k in range(n):
        bounds.append(min(int(round(cum * nw / float(total))), nw - 1))
        cum += counts[k]
    starts = [0.0] + [max(words[b]["start"] - LEAD, 0.0) for b in bounds[1:]]
if not starts:
    log.append("No scene text; cutting evenly")
    starts = [D * k / float(n) for k in range(n)]
# keep every scene at least 1 second and the starts increasing
for k in range(1, n):
    starts[k] = max(starts[k], starts[k - 1] + 1.0)
starts = [min(s, D - 0.5 * (n - k)) if k else 0.0 for k, s in enumerate(starts)]
ends = starts[1:] + [D]

found_idx = [i for i, c in enumerate(entries) if c.get("found")]


def clip_for(i):
    if entries[i].get("found"):
        return i
    return min(found_idx, key=lambda j: abs(j - i))


used_count = {}
scene_files = []
for s in range(n):
    ci = clip_for(s)
    c = entries[ci]
    sd = max(ends[s] - starts[s], 0.3)
    cd = c["real_dur"]
    j = used_count.get(ci, 0)
    used_count[ci] = j + 1
    span = max(cd - sd, 0)
    off = (j * sd) % span if span > 0.2 else 0
    loop = ["-stream_loop", "-1"] if cd < sd + 0.1 else []
    out = "work/scenes/s%02d.mp4" % s
    run(["ffmpeg", "-y", *loop, "-ss", "%.2f" % off, "-i", c["path"], "-t", "%.3f" % sd, "-an",
         "-vf", "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,fps=%d,setsar=1" % (W, H, W, H, FPS),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", out])
    scene_files.append(out)
    log.append("scene %d: %.1fs-%.1fs  clip %s  %s" % (s, starts[s], ends[s], c["id"], c.get("term", "")))

with open("work/scenes/list.txt", "w") as f:
    for p in scene_files:
        f.write("file '%s'\n" % os.path.basename(p))
run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "work/scenes/list.txt", "-c", "copy", "work/video.mp4"])
log.append("Cut %d scenes (total %.1fs)" % (n, D))


# 3. captions: 3 words at a time, current word in yellow
def ts_fmt(t):
    cs = int(round(t * 100))
    return "%d:%02d:%02d.%02d" % (cs // 360000, (cs // 6000) % 60, (cs // 100) % 60, cs % 100)


groups, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) == 3 or w["word"][-1] in ".!?,":
        groups.append(cur)
        cur = []
if cur:
    groups.append(cur)

ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: %d" % W, "PlayResY: %d" % H, "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
       "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
       "MarginR, MarginV, Encoding",
       "Style: Cap,DejaVu Sans,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,8,2,2,60,60,560,1",
       "", "[Events]",
       "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for gi, g in enumerate(groups):
    label = [x["word"].upper().strip(",") for x in g]
    for k, x in enumerate(g):
        start = x["start"]
        if k + 1 < len(g):
            end = g[k + 1]["start"]
        else:
            end = x["end"] + 0.12
            if gi + 1 < len(groups):
                end = min(end, groups[gi + 1][0]["start"])
        parts = []
        for m, text in enumerate(label):
            parts.append("{\\c&H00FFFF&}%s{\\c&HFFFFFF&}" % text if m == k else text)
        ass.append("Dialogue: 0,%s,%s,Cap,,0,0,0,,%s" % (ts_fmt(start), ts_fmt(max(end, start + 0.05)), " ".join(parts)))
open("work/captions.ass", "w").write("\n".join(ass) + "\n")
log.append("Captions: %d groups" % len(groups))


# 4. final encode: video + captions + voice
def encode(crf):
    run(["ffmpeg", "-y", "-i", "work/video.mp4", "-i", audio,
         "-vf", "subtitles=work/captions.ass",
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
         "output/video/final.mp4"])
    return os.path.getsize("output/video/final.mp4")


size = encode(23)
if size > 48 * 1024 * 1024:   # Telegram bots can send files up to 50 MB
    size = encode(28)
final_dur = probe("output/video/final.mp4")
log.append("Final video: %.1fs, %.1f MB" % (final_dur, size / 1048576.0))

# 5. credits for the description
with open("output/video/credits.txt", "w") as f:
    f.write("%s\n\nFootage from Pixabay:\n" % script.get("title", ""))
    seen = set()
    for c in entries:
        if c.get("found") and c["id"] not in seen:
            seen.add(c["id"])
            f.write("- %s by %s\n" % (c["page_url"], c.get("creator")))
save_log()
