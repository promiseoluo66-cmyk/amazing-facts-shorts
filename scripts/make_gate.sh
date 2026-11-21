#!/bin/bash
# Footage, render and quality check. If the footage check drops the topic (exit code 3), the topic is marked and the
# video is not made. If the first video needs review, one more attempt is made with different clips,
# and whichever attempt has fewer problems is kept.
set -u
python3 scripts/factcheck_gate.py || exit 4
python3 scripts/footage.py
rc=$?
if [ $rc -eq 3 ]; then
  echo "Footage check: no fitting clips, dropping this topic"
  python3 scripts/drop_topic.py mark || true
  if [ -n "${GITHUB_OUTPUT:-}" ]; then echo "dropped=true" >> "$GITHUB_OUTPUT"; fi
  exit 0
elif [ $rc -ne 0 ]; then
  exit 1
fi
python3 scripts/render.py || exit 1
python3 scripts/video_check.py || exit 1

if grep -q '"verdict": "review"' output/quality.json 2>/dev/null; then
  echo "Needs review, trying once more with different clips"
  mkdir -p work/first
  cp output/video/final.mp4 output/video/credits.txt output/video/render-status.txt output/quality.json \
     output/footage/footage.json output/footage/footage-status.txt work/first/
  restore_first() {
    cp work/first/final.mp4 work/first/credits.txt work/first/render-status.txt output/video/
    cp work/first/footage.json work/first/footage-status.txt output/footage/
    cp work/first/quality.json output/quality.json
  }
  if FOOTAGE_AVOID=work/first/footage.json python3 scripts/footage.py && python3 scripts/render.py && python3 scripts/video_check.py; then
    python3 - <<'PY'
import json
a = json.load(open("work/first/quality.json"))
b = json.load(open("output/quality.json"))
na, nb = len(a.get("reasons", [])), len(b.get("reasons", []))
open("output/quality-retried.txt", "w").write(
    "A second attempt with different clips was made (first: %d problems, second: %d). %s\n" % (
        na, nb, "The second attempt is the one sent." if nb < na else "The first attempt is the one sent."))
open("work/keep_first", "w").write("yes" if nb >= na else "no")
PY
    if [ "$(cat work/keep_first 2>/dev/null)" = "yes" ]; then restore_first; fi
  else
    echo "The second attempt failed, keeping the first video"
    restore_first
    echo "A second attempt with different clips was tried but failed, so the first video is sent." > output/quality-retried.txt
  fi
fi
if grep -q '"verdict": "review"' output/quality.json 2>/dev/null; then
  echo "BLOCKED: final video still needs quality review; it will not be delivered or uploaded"
  exit 5
fi
exit 0
