"""Deterministic Pillow + FFmpeg renderer for Stickman Engine V2.

Only validated visual choices are rendered. Approved narration and Piper audio
remain read-only inputs; scene text shown on screen is copied from the script.
"""
import argparse
import json
import math
import re
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from scripts.stickman.validate import SceneValidationError, validate_scene_files

WIDTH = 1080
HEIGHT = 1920
FPS = 30
SUPERSAMPLE = 2
MAX_DURATION = 59.5
BACKGROUND = {
    "paper": ((250, 247, 239), (235, 229, 215)),
    "night": ((18, 27, 47), (34, 47, 72)),
    "ocean": ((218, 241, 245), (167, 213, 225)),
    "space": ((24, 20, 48), (53, 39, 83)),
    "forest": ((226, 239, 220), (177, 207, 171)),
    "warm": ((255, 239, 216), (246, 205, 166)),
}
INK = (28, 35, 45)
ACCENT = (37, 119, 184)
PALETTE = {
    "primary": (37, 119, 184), "secondary": (91, 103, 122),
    "accent": (241, 153, 55), "muted": (145, 155, 166),
    "warning": (238, 174, 55), "success": (57, 151, 103),
    "danger": (204, 72, 72), "white": (255, 255, 255), "black": (20, 24, 30),
}
TOKEN = re.compile(r"[a-z0-9]+(?:['’][a-z0-9]+)?", re.I)


class RenderError(ValueError):
    """Raised when renderer inputs or media tools are invalid."""


def _tokens(value):
    return [item.lower().replace("’", "'") for item in TOKEN.findall(value)]


def scene_intervals(script, words):
    """Match approved scene sentences to Piper word timings in exact order."""
    if not isinstance(script, dict) or not isinstance(script.get("scenes"), list):
        raise RenderError("Approved script scenes are missing")
    if not isinstance(words, list) or not words:
        raise RenderError("Piper word timings are missing")
    word_tokens = []
    for item in words:
        if not isinstance(item, dict) or not isinstance(item.get("word"), str):
            raise RenderError("Piper word timing entry is invalid")
        start, end = item.get("start"), item.get("end")
        if (not isinstance(start, (int, float)) or isinstance(start, bool)
                or not isinstance(end, (int, float)) or isinstance(end, bool)
                or not math.isfinite(start) or not math.isfinite(end)
                or start < 0 or end <= start):
            raise RenderError("Piper word timing values are invalid")
        tokens = _tokens(item["word"])
        if len(tokens) != 1:
            raise RenderError("Piper word entry must contain exactly one word")
        if word_tokens and start < word_tokens[-1][2]:
            raise RenderError("Piper word timings overlap or are out of order")
        word_tokens.append((tokens[0], float(start), float(end)))

    intervals = []
    cursor = 0
    for scene in script["scenes"]:
        if not isinstance(scene, dict) or not isinstance(scene.get("text"), str):
            raise RenderError("Approved script scene text is invalid")
        expected = _tokens(scene["text"])
        if not expected:
            raise RenderError("Approved script scene text is empty")
        actual = [item[0] for item in word_tokens[cursor:cursor + len(expected)]]
        if actual != expected:
            raise RenderError("Piper words do not match approved script scene order")
        selected = word_tokens[cursor:cursor + len(expected)]
        intervals.append((selected[0][1], selected[-1][2]))
        cursor += len(expected)
    if cursor != len(word_tokens):
        raise RenderError("Piper word timings do not exactly match approved narration")
    return intervals



def fit_scene_intervals(intervals, audio_duration):
    """Keep Piper pauses, start at video time zero, and end with the audio."""
    if not intervals or not isinstance(audio_duration, (int, float)) or isinstance(audio_duration, bool):
        raise RenderError("Scene timeline or audio duration is invalid")
    if not math.isfinite(audio_duration) or audio_duration <= 0:
        raise RenderError("Scene timeline or audio duration is invalid")
    if intervals[-1][1] > audio_duration:
        raise RenderError("Piper narration timings extend beyond the audio")
    if len(intervals) == 1:
        fitted = [(0.0, float(audio_duration))]
    else:
        fitted = [(0.0, intervals[1][0])]
        fitted.extend((intervals[i][0], intervals[i + 1][0])
                      for i in range(1, len(intervals) - 1))
        fitted.append((intervals[-1][0], float(audio_duration)))
    previous_end = -1.0
    for start, end in fitted:
        if (not math.isfinite(start) or not math.isfinite(end)
                or start < previous_end or end <= start):
            raise RenderError("Scene timeline contains an invalid or overlapping interval")
        previous_end = end
    return fitted


def validate_output_profile(width, height, fps):
    """Enforce the existing vertical Shorts output contract."""
    if (width, height, fps) != (WIDTH, HEIGHT, FPS):
        raise RenderError("Output profile must be 1080x1920 at 30 fps")

def _font(size, bold=False):
    candidates = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"]
    )
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _wrap_text(draw, text, font, max_width):
    words = text.split()
    lines, current = [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        if current and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def _draw_background(draw, scene, width, height):
    top, bottom = BACKGROUND[scene["background"]]
    for y in range(height):
        ratio = y / max(1, height - 1)
        color = tuple(round(top[i] * (1 - ratio) + bottom[i] * ratio) for i in range(3))
        draw.line((0, y, width, y), fill=color)
    # Restrained decorative dots; deterministic and independent of model text.
    dot = (255, 255, 255) if scene["background"] in ("night", "space") else (255, 255, 255)
    for x in range(width // 9, width, width // 5):
        for y in range(height // 12, height, height // 7):
            draw.ellipse((x, y, x + 5, y + 5), fill=dot)


def _draw_character(draw, character, width, height):
    x, y = character["x"] * width, character["y"] * height
    scale = character["scale"] * width / 1080
    r = 34 * scale
    stroke = max(4, round(10 * scale))
    head_y = y - 250 * scale
    body_top, body_bottom = head_y + r + 8 * scale, y - 82 * scale
    color = INK
    draw.ellipse((x-r, head_y-r, x+r, head_y+r), outline=color, width=stroke)
    draw.line((x, body_top, x, body_bottom), fill=color, width=stroke)
    pose = character["pose"]
    arm_y = body_top + 65 * scale
    if pose in ("pointing_left", "pointing_right"):
        direction = -1 if pose == "pointing_left" else 1
        arms = [(x, arm_y, x + direction * 150 * scale, arm_y - 55 * scale)]
    elif pose in ("celebrating", "waving", "surprised"):
        arms = [(x, arm_y, x - 105 * scale, arm_y - 110 * scale),
                (x, arm_y, x + 105 * scale, arm_y - 110 * scale)]
    elif pose in ("thinking", "explaining", "holding"):
        arms = [(x, arm_y, x - 95 * scale, arm_y + 85 * scale),
                (x, arm_y, x + 95 * scale, arm_y - 70 * scale)]
    elif pose == "shrugging":
        arms = [(x, arm_y, x - 110 * scale, arm_y - 30 * scale),
                (x, arm_y, x + 110 * scale, arm_y - 30 * scale)]
    else:
        arms = [(x, arm_y, x - 90 * scale, arm_y + 95 * scale),
                (x, arm_y, x + 90 * scale, arm_y + 95 * scale)]
    for points in arms:
        draw.line(points, fill=color, width=stroke)
    hip = body_bottom
    if pose in ("sitting", "lying"):
        legs = [(x, hip, x - 95 * scale, hip + 80 * scale),
                (x - 95 * scale, hip + 80 * scale, x + 35 * scale, hip + 80 * scale)]
    elif pose == "running":
        legs = [(x, hip, x - 110 * scale, hip + 125 * scale),
                (x, hip, x + 110 * scale, hip + 70 * scale)]
    else:
        legs = [(x, hip, x - 75 * scale, y),
                (x, hip, x + 75 * scale, y)]
    for points in legs:
        draw.line(points, fill=color, width=stroke)
    eye_y = head_y - 2 * scale
    eye_offset = 12 * scale
    for eye_x in (x - eye_offset, x + eye_offset):
        draw.ellipse((eye_x - 3*scale, eye_y - 3*scale, eye_x + 3*scale, eye_y + 3*scale), fill=color)
    if character["expression"] in ("happy", "excited"):
        draw.arc((x-13*scale, head_y+3*scale, x+13*scale, head_y+22*scale), 0, 180, fill=color, width=max(2, stroke//3))
    elif character["expression"] in ("surprised", "curious"):
        draw.ellipse((x-5*scale, head_y+8*scale, x+5*scale, head_y+19*scale), outline=color, width=max(2, stroke//3))


def _draw_prop(draw, prop, width, height):
    x, y = prop["x"] * width, prop["y"] * height
    radius = 42 * prop["scale"] * width / 1080
    color = PALETTE.get(prop.get("color", "accent"), ACCENT)
    kind = prop["kind"]
    if kind in ("sun", "star", "coin", "planet", "moon", "number_badge", "question_mark", "check_mark", "cross_mark"):
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color, outline=INK, width=3)
        if kind == "sun":
            for angle in range(0, 360, 45):
                import math as _math
                a = _math.radians(angle)
                draw.line((x+math.cos(a)*radius*1.2, y+math.sin(a)*radius*1.2,
                           x+math.cos(a)*radius*1.55, y+math.sin(a)*radius*1.55), fill=color, width=5)
        elif kind == "check_mark":
            draw.line((x-radius*.5, y, x-radius*.1, y+radius*.4, x+radius*.55, y-radius*.5), fill="white", width=7)
        elif kind == "cross_mark":
            draw.line((x-radius*.4, y-radius*.4, x+radius*.4, y+radius*.4), fill="white", width=7)
            draw.line((x+radius*.4, y-radius*.4, x-radius*.4, y+radius*.4), fill="white", width=7)
        else:
            draw.ellipse((x-radius*.12, y-radius*.12, x+radius*.12, y+radius*.12), fill="white")
    elif kind in ("tree", "flower", "leaf"):
        draw.line((x, y+radius, x, y-radius*.25), fill=(92, 111, 67), width=7)
        draw.ellipse((x-radius, y-radius, x+radius, y+radius*.3), fill=color, outline=INK, width=3)
    elif kind in ("lightning", "flame", "ice_crystal"):
        points = [(x, y-radius), (x-radius*.45, y+radius*.1), (x-radius*.05, y+radius*.1),
                  (x-radius*.25, y+radius), (x+radius*.55, y-radius*.05), (x+radius*.12, y-radius*.05)]
        draw.polygon(points, fill=color, outline=INK)
    else:
        draw.rounded_rectangle((x-radius, y-radius*.7, x+radius, y+radius*.7),
                               radius=max(5, int(radius*.2)), fill=color, outline=INK, width=3)
        draw.line((x-radius*.5, y, x+radius*.5, y), fill="white", width=4)
        draw.line((x, y-radius*.35, x, y+radius*.35), fill="white", width=4)


def render_scene_image(scene, script_scene, width=WIDTH, height=HEIGHT):
    """Render one deterministic RGB scene image at the requested size."""
    if scene.get("background") not in BACKGROUND:
        raise RenderError("Scene background is not supported")
    factor = SUPERSAMPLE
    w, h = width * factor, height * factor
    image = Image.new("RGB", (w, h), BACKGROUND[scene["background"]][0])
    draw = ImageDraw.Draw(image)
    _draw_background(draw, scene, w, h)
    for connector in scene.get("connectors", []):
        color = PALETTE.get(connector.get("color", "accent"), ACCENT)
        start = (connector["from_x"] * w, connector["from_y"] * h)
        end = (connector["to_x"] * w, connector["to_y"] * h)
        draw.line((start, end), fill=color, width=8 * factor)
        if connector["kind"] != "line":
            import math as _math
            angle = _math.atan2(end[1]-start[1], end[0]-start[0])
            size = 24 * factor
            left = (end[0]-size*_math.cos(angle-0.5), end[1]-size*_math.sin(angle-0.5))
            right = (end[0]-size*_math.cos(angle+0.5), end[1]-size*_math.sin(angle+0.5))
            draw.polygon([end, left, right], fill=color)
    for prop in scene.get("props", []):
        _draw_prop(draw, prop, w, h)
    for character in scene.get("characters", []):
        _draw_character(draw, character, w, h)

    # The only on-screen sentence is the exact approved script scene text.
    font = _font(48 * factor, bold=True)
    lines = _wrap_text(draw, script_scene["text"], font, w - 150 * factor)
    line_height = 62 * factor
    box_height = len(lines) * line_height + 70 * factor
    top = h - box_height - 105 * factor
    draw.rounded_rectangle((55*factor, top, w-55*factor, h-55*factor),
                           radius=30*factor, fill=(255,255,255), outline=(220,225,230), width=3*factor)
    draw.multiline_text((90*factor, top+35*factor), "\n".join(lines), font=font,
                        fill=INK, spacing=12*factor)
    return image.resize((width, height), Image.Resampling.LANCZOS).convert("RGB")


def camera_filter(scene, frames, width=WIDTH, height=HEIGHT, fps=FPS):
    """Build a filter using only schema-approved camera and motion presets."""
    camera = scene.get("camera")
    if camera not in ("static", "zoom_in", "zoom_out", "pan_left", "pan_right"):
        raise RenderError("Scene camera preset is not supported")
    motion = scene.get("motion")
    if motion not in ("none", "subtle_bob", "pulse_props", "draw_connectors", "entrance_pop"):
        raise RenderError("Scene motion preset is not supported")
    if not isinstance(frames, int) or frames < 1 or frames > round(MAX_DURATION * fps):
        raise RenderError("Scene frame count is outside the safe range")

    if camera == "zoom_in":
        zoom = "min(1.0+on*0.0012,1.08)"
    elif camera == "zoom_out":
        zoom = "max(1.08-on*0.0012,1.0)"
    elif camera in ("pan_left", "pan_right"):
        # Overscan gives the camera room to pan without exposing empty edges.
        zoom = "1.08"
    else:
        zoom = "1.0"

    if motion == "subtle_bob" and camera == "static":
        zoom = "1.025"
    elif motion == "pulse_props":
        zoom = "1.0+0.025*(0.5+0.5*sin(on*6.28318/%d))" % max(1, frames // 2)
    elif motion == "entrance_pop":
        zoom = "max(1.0,1.14-on*0.004)"
    elif motion == "draw_connectors":
        # A slow, restrained push-in draws attention to the already-rendered diagram.
        zoom = "min(1.0+on*0.0005,1.04)"

    x_expr = "iw/2-(iw/zoom/2)"
    if camera == "pan_left":
        x_expr = "min(iw-iw/zoom,max(0,(iw-iw/zoom)*on/%d))" % frames
    elif camera == "pan_right":
        x_expr = "max(0,(iw-iw/zoom)*(1-on/%d))" % frames
    y_expr = "ih/2-(ih/zoom/2)"
    if motion == "subtle_bob":
        y_expr += "+2*sin(on/8)"
    return "zoompan=z='%s':x='%s':y='%s':d=%d:s=%dx%d:fps=%d,setsar=1,format=yuv420p" % (
        zoom, x_expr, y_expr, frames, width, height, fps
    )


def _run(command):
    return subprocess.run(command, capture_output=True, text=True, check=False)


def render_video(script_path="output/script.json", scene_plan_path="output/stickman/scenes.json",
                 words_path="output/voice/words.json", audio_path="output/voice/narration.mp3",
                 output_path="output/video/final.mp4", width=WIDTH, height=HEIGHT, fps=FPS):
    """Render to a temporary file and replace the final output only on success."""
    validate_output_profile(width, height, fps)
    for binary in ("ffmpeg", "ffprobe"):
        if shutil.which(binary) is None:
            raise RenderError(binary + " is not installed")
    for path in (script_path, scene_plan_path, words_path, audio_path):
        if not Path(path).is_file():
            raise RenderError("Required render input is missing")
    validation = validate_scene_files(scene_plan_path, script_path)
    script = json.loads(Path(script_path).read_text(encoding="utf-8"))
    plan = json.loads(Path(scene_plan_path).read_text(encoding="utf-8"))
    words = json.loads(Path(words_path).read_text(encoding="utf-8"))
    intervals = scene_intervals(script, words)
    probe = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                  "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)])
    try:
        audio_duration = float(probe.stdout.strip())
    except (ValueError, AttributeError):
        raise RenderError("Narration audio duration could not be read")
    if probe.returncode or not math.isfinite(audio_duration) or not 15 <= audio_duration <= MAX_DURATION:
        raise RenderError("Narration duration is outside the Shorts limit")
    intervals = fit_scene_intervals(intervals, audio_duration)
    if intervals[-1][1] - intervals[0][0] > MAX_DURATION:
        raise RenderError("Rendered scene timeline exceeds the Shorts limit")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output_tmp = output.with_name(output.stem + ".tmp" + output.suffix)
    with tempfile.TemporaryDirectory(prefix="stickman-render-") as temp:
        temp_path = Path(temp)
        segments = []
        for index, (scene, script_scene, interval) in enumerate(zip(plan["scenes"], script["scenes"], intervals)):
            duration = interval[1] - interval[0]
            frames = max(1, round(duration * fps))
            image_path = temp_path / ("scene-%02d.png" % index)
            segment_path = temp_path / ("segment-%02d.mp4" % index)
            render_scene_image(scene, script_scene, width, height).save(image_path, format="PNG")
            filt = camera_filter(scene, frames, width, height, fps)
            result = _run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-loop", "1", "-i", str(image_path), "-vf", filt,
                "-frames:v", str(frames), "-an", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                str(segment_path),
            ])
            if result.returncode or not segment_path.is_file() or segment_path.stat().st_size == 0:
                raise RenderError("FFmpeg failed while rendering scene %d" % index)
            segments.append(segment_path)
        concat_file = temp_path / "concat.txt"
        concat_file.write_text("".join("file '%s'\n" % p.as_posix() for p in segments), encoding="utf-8")
        silent_video = temp_path / "silent.mp4"
        joined = _run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat",
                       "-safe", "0", "-i", str(concat_file), "-c", "copy", str(silent_video)])
        if joined.returncode:
            raise RenderError("FFmpeg could not join rendered scenes")
        muxed = _run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                      "-i", str(silent_video), "-i", str(audio_path),
                      "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                      "-c:a", "aac", "-b:a", "128k", "-shortest",
                      "-movflags", "+faststart", str(output_tmp)])
        if muxed.returncode or not output_tmp.is_file() or output_tmp.stat().st_size == 0:
            raise RenderError("FFmpeg could not attach the approved narration")
        os.replace(output_tmp, output)
    return {"verdict": "rendered", "width": width, "height": height,
            "fps": fps, "scene_count": len(plan["scenes"]),
            "duration": round(audio_duration, 3), "validation": validation["verdict"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Render Stickman Engine V2 video.")
    parser.add_argument("--script", default="output/script.json")
    parser.add_argument("--scene-plan", default="output/stickman/scenes.json")
    parser.add_argument("--words", default="output/voice/words.json")
    parser.add_argument("--audio", default="output/voice/narration.mp3")
    parser.add_argument("--output", default="output/video/final.mp4")
    args = parser.parse_args(argv)
    try:
        result = render_video(args.script, args.scene_plan, args.words, args.audio, args.output)
        print(json.dumps(result, sort_keys=True))
        print("STICKMAN_RENDER_PASS")
        return 0
    except (RenderError, SceneValidationError, OSError, ValueError) as exc:
        print(json.dumps({"verdict": "fail", "error": type(exc).__name__}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
