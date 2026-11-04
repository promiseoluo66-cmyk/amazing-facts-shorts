"""Step 7: voice + footage + captions + music -> output/video/final.mp4 (1080x1920, H.264).
Each scene is cut to the time its sentence is spoken, so the footage matches the narration.
The music is generated here with ffmpeg (original sound, no licence needed) and dips under the voice."""
import json
import os
import subprocess
import sys

W, H, FPS = 1080, 1920, 30
LEAD = 0.08          # a scene's picture starts slightly before its first spoken word
MUSIC_VOLUME = 0.8   # raise for louder music, lower for quieter
log = []

for d in ("work/clips", "work/scenes", "output/video"):
    os.makedirs(d, exist_ok=True)


def run(cmd, soft=False):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        log.append("COMMAND FAILED: %s\n%s" % (" ".join(cmd[:6]), r.stderr.strip()[-600:]))
        if soft:
            return None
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

AUD = probe(audio)
D = AUD + 0.3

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


# 3. captions: 2 words at a time, big and bold; the spoken word is yellow and pops
def ts_fmt(t):
    cs = int(round(t * 100))
    return "%d:%02d:%02d.%02d" % (cs // 360000, (cs // 6000) % 60, (cs // 100) % 60, cs % 100)


groups, cur = [], []
for w in words:
    cur.append(w)
    chars = sum(len(x["word"]) for x in cur)
    if len(cur) == 2 or w["word"][-1] in ".!?," or chars > 14:
        groups.append(cur)
        cur = []
if cur:
    groups.append(cur)

ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: %d" % W, "PlayResY: %d" % H, "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
       "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
       "MarginR, MarginV, Encoding",
       "Style: Cap,DejaVu Sans,112,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,2,0,1,10,5,2,40,40,600,1",
       "", "[Events]",
       "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
POP = "{\\c&H00FFFF&\\fscx128\\fscy128\\t(0,140,\\fscx100\\fscy100)}%s{\\c&HFFFFFF&\\fscx100\\fscy100}"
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
        parts = [POP % text if m == k else text for m, text in enumerate(label)]
        ass.append("Dialogue: 0,%s,%s,Cap,,0,0,0,,%s" % (ts_fmt(start), ts_fmt(max(end, start + 0.05)), " ".join(parts)))
open("work/captions.ass", "w").write("\n".join(ass) + "\n")
log.append("Captions: %d groups" % len(groups))

# 4. music: deep drone plus a slow low pulse, made from scratch with ffmpeg (no licence, no download)
music_ok = False
if run(["ffmpeg", "-y",
        "-f", "lavfi", "-i", "sine=f=55:d=%.2f:sample_rate=44100" % AUD,
        "-f", "lavfi", "-i", "sine=f=82.41:d=%.2f:sample_rate=44100" % AUD,
        "-f", "lavfi", "-i", "sine=f=110:d=%.2f:sample_rate=44100" % AUD,
        "-f", "lavfi", "-i", "sine=f=164.81:d=%.2f:sample_rate=44100" % AUD,
        "-f", "lavfi", "-i", "aevalsrc='0.9*sin(2*PI*48*t)*exp(-5*mod(t,1.3))':d=%.2f:s=44100" % AUD,
        "-filter_complex",
        "[0]volume=0.5[a];[1]volume=0.35,tremolo=f=0.15:d=0.5[b];[2]volume=0.22,tremolo=f=0.11:d=0.6[c];"
        "[3]volume=0.08,tremolo=f=0.2:d=0.7[d];[4]volume=0.6[p];"
        "[a][b][c][d][p]amix=inputs=5:normalize=0,lowpass=f=450,aecho=0.8:0.6:600|1100:0.3|0.2,"
        "afade=t=in:d=2,afade=t=out:st=%.2f:d=2.5[m]" % max(AUD - 2.5, 0),
        "-map", "[m]", "-ac", "2", "work/music.wav"], soft=True):
    music_ok = True
log.append("Music: %s" % ("generated" if music_ok else "FAILED, voice only"))


# 5. final encode: video + captions + voice (+ music that dips under the voice)
def encode(crf):
    if music_ok:
        fc = ("[0:v]subtitles=work/captions.ass[v];"
              "[1:a]asplit=2[v1][v2];"
              "[2:a]volume=%.2f[mq];"
              "[mq][v1]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=600[md];"
              "[v2][md]amix=inputs=2:duration=first:normalize=0[a]" % MUSIC_VOLUME)
        cmd = ["ffmpeg", "-y", "-i", "work/video.mp4", "-i", audio, "-i", "work/music.wav",
               "-filter_complex", fc, "-map", "[v]", "-map", "[a]"]
    else:
        cmd = ["ffmpeg", "-y", "-i", "work/video.mp4", "-i", audio,
               "-vf", "subtitles=work/captions.ass", "-map", "0:v", "-map", "1:a"]
    run(cmd + ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", "output/video/final.mp4"])
    return os.path.getsize("output/video/final.mp4")


size = encode(23)
if size > 48 * 1024 * 1024:   # Telegram bots can send files up to 50 MB
    size = encode(28)
final_dur = probe("output/video/final.mp4")
log.append("Final video: %.1fs, %.1f MB" % (final_dur, size / 1048576.0))

# 6. credits for the description
with open("output/video/credits.txt", "w") as f:
    f.write("%s\n\nFootage from Pixabay:\n" % script.get("title", ""))
    seen = set()
    for c in entries:
        if c.get("found") and c["id"] not in seen:
            seen.add(c["id"])
            f.write("- %s by %s\n" % (c["page_url"], c.get("creator")))
    f.write("\nMusic: generated for this channel (original, no licence needed).\n")
save_log()
