"""Public adapter from the channel pipeline to the existing Stickman Engine V2.

This module deliberately contains no rendering, validation, or media-QC logic.
The implementation remains authoritative in scripts.stickman.pipeline.
"""
from scripts.stickman.pipeline import run_pipeline


def run_engine_v2(
    script_path="output/script.json",
    scene_plan_path="output/stickman/scenes.json",
    words_path="output/voice/words.json",
    audio_path="output/voice/narration.mp3",
    video_path="output/video/final.mp4",
    quality_path="output/quality.json",
):
    """Delegate one render job to Engine V2 without changing its contracts."""
    return run_pipeline(
        script_path=script_path,
        scene_plan_path=scene_plan_path,
        words_path=words_path,
        audio_path=audio_path,
        video_path=video_path,
        quality_path=quality_path,
    )
