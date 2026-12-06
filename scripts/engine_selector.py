"""Validated production video-engine selection.

Stock footage remains the default. Stickman must be explicitly selected.
No routing state is mutated here, so repeated runs are deterministic.
"""
import argparse
import json
import os
from pathlib import Path

CONFIG = Path("data/engine_routing.json")
ALLOWED = {"stock_footage", "json_animation"}


def choose_engine(config_path=CONFIG, requested=None):
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if config.get("schema_version") != 1:
        raise ValueError("Unsupported engine-routing schema")
    mode = config.get("mode")
    if mode != "fixed":
        raise ValueError("Only fixed routing is enabled; alternation is not implemented")
    default = config.get("default_engine")
    available = config.get("available_engines")
    if default != "stock_footage" or not isinstance(available, list):
        raise ValueError("Routing config must preserve stock-footage default")
    if not set(available).issubset(ALLOWED) or default not in available:
        raise ValueError("Routing config contains an unsupported engine")
    selection = (requested or os.environ.get("VIDEO_ENGINE", "") or default).strip()
    if selection not in ALLOWED or selection not in available:
        raise ValueError("Requested engine is not enabled in routing config")
    return selection


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--requested", default="")
    parser.add_argument("--config", default=str(CONFIG))
    args = parser.parse_args()
    try:
        print(choose_engine(args.config, args.requested))
    except (OSError, json.JSONDecodeError, ValueError):
        print("ENGINE_SELECTION_BLOCKED", file=os.sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
