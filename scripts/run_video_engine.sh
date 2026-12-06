#!/usr/bin/env bash
# Select one validated engine. Both paths produce output/video/final.mp4 and
# output/quality.json; approval and Telegram delivery remain downstream/shared.
set -euo pipefail
ENGINE="$(python3 scripts/engine_selector.py --requested "${VIDEO_ENGINE_REQUEST:-}")"
echo "Selected video engine: ${ENGINE}"
if [ -n "${GITHUB_OUTPUT:-}" ]; then
  echo "engine=${ENGINE}" >> "${GITHUB_OUTPUT}"
fi

case "${ENGINE}" in
  stock_footage)
    bash scripts/make_gate.sh
    ;;
  json_animation)
    # Enforce the same source-backed factual gate before either renderer runs.
    python3 scripts/factcheck_gate.py
    python3 scripts/stickman/scene_generate.py --script output/script.json --output output/stickman/scenes.json
    python3 -m scripts.stickman.pipeline \
      --script output/script.json \
      --scene-plan output/stickman/scenes.json \
      --words output/voice/words.json \
      --audio output/voice/narration.mp3 \
      --video output/video/final.mp4 \
      --quality output/quality.json
    ;;
  *)
    echo "ENGINE_ROUTING_BLOCKED" >&2
    exit 2
    ;;
esac
