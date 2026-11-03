"""Step 5: output/script.json -> output/voice/narration.mp3 + words.json (Piper, deep male voice)."""
import json
import os
import re
import subprocess
import sys

VOICE = os.environ.get("VOICE") or "en_US-joe-medium"
PY = ".venv/bin/python3"
log = []


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def dur(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(r.stdout.strip())


def fail(msg):
    log.append(msg)
    open("output/voice/voice-status.txt", "w").write("\n".join(log) + "\n")
    print("\n".join(log))
    sys.exit(1)


os.makedirs("voices", exist_ok=True)
os.makedirs("work", exist_ok=True)
os.makedirs("output/voice", exist_ok=True)

# slightly lower the pitch (keeps tempo), add low-end weight, level the volume
DEEP = ("asetrate=20727,aresample=44100,atempo=1.0638,"
        "equalizer=f=110:t=h:width=120:g=3,loudnorm=I=-16:TP=-1.5:LRA=11")

data = json.load(open("output/script.json"))
text = data["narration"].strip()
sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]

r = run([PY, "-m", "piper.download_voices", VOICE, "--data-dir", "voices"])
if r.returncode != 0:
    fail("DOWNLOAD FAILED %s: %s" % (VOICE, r.stderr.strip()[-300:]))

for i, s in enumerate(sentences):
    out = "work/s%02d.wav" % i
    r = run([PY, "-m", "piper", "-m", VOICE, "--data-dir", "voices", "-f", out], input=s)
    if r.returncode != 0 or not os.path.exists(out):
        fail("SPEAK FAILED on sentence %d: %s" % (i, r.stderr.strip()[-300:]))

rate = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate",
            "-of", "csv=p=0", "work/s00.wav"]).stdout.strip()
GAP = 0.18
run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=%s:cl=mono" % rate, "-t", str(GAP), "work/gap.wav"])
durations = [dur("work/s%02d.wav" % i) for i in range(len(sentences))]
with open("work/list.txt", "w") as f:
    for i in range(len(sentences)):
        f.write("file 's%02d.wav'\n" % i)
        if i < len(sentences) - 1:
            f.write("file 'gap.wav'\n")
run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "work/list.txt", "-c", "copy", "work/raw.wav"])
raw_total = dur("work/raw.wav")
r = run(["ffmpeg", "-y", "-i", "work/raw.wav", "-af", DEEP, "-ar", "44100", "-ac", "1",
         "-codec:a", "libmp3lame", "-b:a", "128k", "output/voice/narration.mp3"])
if r.returncode != 0:
    fail("FILTER FAILED: %s" % r.stderr.strip()[-400:])
final_total = dur("output/voice/narration.mp3")
scale = final_total / raw_total

# word timings: spread each sentence's time over its words by length
words, t = [], 0.0
for i, s in enumerate(sentences):
    ws = s.split()
    weights = [len(w) + 1 for w in ws]
    tot = sum(weights)
    start = t
    for w, wt in zip(ws, weights):
        end = start + durations[i] * wt / tot
        words.append({"word": w, "start": round(start * scale, 3), "end": round(end * scale, 3)})
        start = end
    t += durations[i] + GAP
json.dump(words, open("output/voice/words.json", "w"), indent=1)

log.append("Voice: %s, %d sentences, %d words, %.1f seconds" % (VOICE, len(sentences), len(words), final_total))
if final_total > 59:
    log.append("WARNING: longer than 59 seconds, too long for a Short")
open("output/voice/voice-status.txt", "w").write("\n".join(log) + "\n")
print("\n".join(log))
