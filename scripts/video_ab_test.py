"""Run a CPU-only A/B render with identical source clips, audio and project data.

Prerequisites:
- output/script.json, output/footage/footage.json
- output/voice/narration.mp3, output/voice/words.json
- FFmpeg and ffprobe available on PATH

The source clips and one soundtrack are downloaded before timing so both render
measurements focus on the renderer rather than network download differences.
"""
import json
import os
import shutil
import subprocess
import sys
import time

W, H, FPS = 1080, 1920, 30
MAX_OUTPUT_BYTES = 48_000_000
OUT_DIR = "ab-test-output"
STILL_SECONDS = 8.0
MUSIC_URL = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Unlight.mp3"


def run(cmd, *, check=True, capture_output=False):
    return subprocess.run(
        cmd,
        check=check,
        text=True,
        stdout=subprocess.PIPE if capture_output else None,
        stderr=subprocess.PIPE if capture_output else None,
    )


def ffprobe(path):
    result = run(
        [
            "ffprobe", "-v", "error", "-show_entries",
            "stream=codec_type,width,height,avg_frame_rate:format=duration",
            "-of", "json", path,
        ],
        capture_output=True,
    )
    info = json.loads(result.stdout)
    video = next((stream for stream in info.get("streams", [])
                  if stream.get("codec_type") == "video"), None)
    if not video:
        raise RuntimeError("No video stream in " + path)
    numerator, denominator = video.get("avg_frame_rate", "0/1").split("/")
    fps = float(numerator) / max(float(denominator), 1.0)
    duration = float(info.get("format", {}).get("duration", 0))
    size = os.path.getsize(path)
    return {
        "width": int(video.get("width", 0)),
        "height": int(video.get("height", 0)),
        "fps": fps,
        "duration_seconds": duration,
        "size_bytes": size,
    }


def prepare_sources():
    os.makedirs("work/clips", exist_ok=True)
    entries = json.load(open("output/footage/footage.json", encoding="utf-8"))
    found = [entry for entry in entries if entry.get("found")]
    if not found:
        raise RuntimeError("The archived job contains no usable footage clips")

    downloaded = []
    for index, entry in enumerate(entries):
        if not entry.get("found"):
            continue
        path = "work/clips/c%d.mp4" % index
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            run(["curl", "-fsSL", "-m", "300", "-o", path, entry["url"]])
        probe_result = run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path],
            capture_output=True,
        )
        duration = float(probe_result.stdout.strip())
        if duration <= 0:
            raise RuntimeError("Invalid downloaded source clip: " + path)
        width = int(entry.get("width") or 0)
        height = int(entry.get("height") or 0)
        is_1080p = min(width, height) >= 1080 and max(width, height) >= 1920
        downloaded.append({
            "id": entry.get("id"),
            "path": path,
            "width": width,
            "height": height,
            "is_1080p_or_better": is_1080p,
        })

    os.makedirs("work", exist_ok=True)
    music_path = "work/ab-test-music.mp3"
    run(["curl", "-fsSL", "-m", "120", "-o", music_path, MUSIC_URL])
    music_info = run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", music_path],
        capture_output=True,
    )
    if float(music_info.stdout.strip()) < 20:
        raise RuntimeError("The shared A/B soundtrack download is too short")
    return downloaded, music_path


def clean_render_outputs():
    shutil.rmtree("work/scenes", ignore_errors=True)
    shutil.rmtree("output/video", ignore_errors=True)
    os.makedirs("work/scenes", exist_ok=True)
    os.makedirs("output/video", exist_ok=True)


def render_variant(enabled, label, music_path):
    clean_render_outputs()
    env = os.environ.copy()
    env["VIDEO_ENHANCEMENT"] = "1" if enabled else "0"
    env["MUSIC_URL_OVERRIDE"] = "file://" + os.path.abspath(music_path)

    start = time.perf_counter()
    result = subprocess.run(
        [sys.executable, "scripts/render.py"],
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    elapsed = time.perf_counter() - start

    os.makedirs(OUT_DIR, exist_ok=True)
    log_path = os.path.join(OUT_DIR, label + "-render.log")
    with open(log_path, "w", encoding="utf-8") as handle:
        handle.write(result.stdout or "")
    if result.returncode != 0:
        raise RuntimeError("%s renderer failed; see %s" % (label, log_path))

    rendered = "output/video/final.mp4"
    if not os.path.isfile(rendered):
        raise RuntimeError("%s renderer did not produce final.mp4" % label)
    saved = os.path.join(OUT_DIR, label + ".mp4")
    shutil.copy2(rendered, saved)

    info = ffprobe(saved)
    if (info["width"], info["height"]) != (W, H):
        raise RuntimeError("%s output is not 1080x1920: %s" % (label, info))
    if abs(info["fps"] - FPS) > 0.01:
        raise RuntimeError("%s output is not 30 fps: %s" % (label, info))
    if info["size_bytes"] >= MAX_OUTPUT_BYTES:
        raise RuntimeError("%s output is not under 48 MB: %s" % (label, info))

    return {
        "label": label,
        "enhancement_enabled": enabled,
        "render_seconds": round(elapsed, 2),
        **info,
    }


def extract_still(source, destination):
    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-ss", str(STILL_SECONDS), "-i", source,
        "-frames:v", "1", "-vf", "scale=540:960",
        "-q:v", "2", destination,
    ])
    if not os.path.isfile(destination) or os.path.getsize(destination) == 0:
        raise RuntimeError("Could not extract comparison still: " + destination)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    script = json.load(open("output/script.json", encoding="utf-8"))
    clips, music_path = prepare_sources()

    # Both runs use the same script, saved footage choices, generated narration,
    # word timings, downloaded source clips and downloaded music file.
    baseline = render_variant(False, "baseline-no-filters", music_path)
    enhanced = render_variant(True, "enhanced-cpu-ffmpeg", music_path)

    extract_still(os.path.join(OUT_DIR, "baseline-no-filters.mp4"),
                  os.path.join(OUT_DIR, "baseline-still.jpg"))
    extract_still(os.path.join(OUT_DIR, "enhanced-cpu-ffmpeg.mp4"),
                  os.path.join(OUT_DIR, "enhanced-still.jpg"))

    # Keep the artifact compact: the requested stills and measurements are enough.
    os.remove(os.path.join(OUT_DIR, "baseline-no-filters.mp4"))
    os.remove(os.path.join(OUT_DIR, "enhanced-cpu-ffmpeg.mp4"))

    eligible = sum(1 for clip in clips if clip["is_1080p_or_better"])
    delta = ((enhanced["render_seconds"] / baseline["render_seconds"]) - 1) * 100 \
        if baseline["render_seconds"] else 0
    report = {
        "job_title": script.get("title", "Archived job"),
        "source_job": os.environ.get("AB_TEST_JOB_ID", "S18"),
        "source_clips": len(clips),
        "source_clips_1080p_or_better": eligible,
        "still_timestamp_seconds": STILL_SECONDS,
        "baseline": baseline,
        "enhanced": enhanced,
        "enhanced_render_time_change_percent": round(delta, 1),
        "note": (
            "The archived job did not contain its original narration MP3. "
            "The existing Piper voice script regenerated narration once from the archived script; "
            "the same regenerated audio and word timings were reused for both renders."
        ),
    }
    with open(os.path.join(OUT_DIR, "report.json"), "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)

    mb_before = baseline["size_bytes"] / 1_000_000
    mb_after = enhanced["size_bytes"] / 1_000_000
    markdown = [
        "# CPU-only video enhancement A/B test",
        "",
        "**Archived job:** %s (%s)" % (report["job_title"], report["source_job"]),
        "",
        "**Source footage:** %d clips; %d/%d were 1080p or higher." %
        (len(clips), eligible, len(clips)),
        "",
        "| Render | Filters | Time | Output size | Resolution | FPS | Duration |",
        "|---|---|---:|---:|---:|---:|---:|",
        "| Baseline | Off | %.2f s | %.2f MB | %dx%d | %.0f | %.2f s |" %
        (baseline["render_seconds"], mb_before, baseline["width"], baseline["height"],
         baseline["fps"], baseline["duration_seconds"]),
        "| Enhanced | Source denoise + post-scale colour/sharpen | %.2f s | %.2f MB | %dx%d | %.0f | %.2f s |" %
        (enhanced["render_seconds"], mb_after, enhanced["width"], enhanced["height"],
         enhanced["fps"], enhanced["duration_seconds"]),
        "",
        "**Render-time change with filters:** %+0.1f%%." % delta,
        "",
        "**Still-frame comparison:** both images were extracted at %.1f seconds." % STILL_SECONDS,
        "",
        "- Baseline: baseline-still.jpg",
        "- Enhanced: enhanced-still.jpg",
        "",
        "**Output checks:** both renders passed 1080x1920, 30 FPS and under 48 MB.",
        "",
        "**Fair-test note:** clips and soundtrack were downloaded before timing; the same archived script, footage selection, regenerated narration, word timings, clips and soundtrack were used for both runs.",
        "",
        report["note"],
    ]
    with open(os.path.join(OUT_DIR, "report.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(markdown) + "\n")
    print("\n".join(markdown))


if __name__ == "__main__":
    main()
