#!/usr/bin/env python3
"""Motion strips (pipeline/motion.md): one frame every N frames across each camera move and transition, tiled.

usage:
  motion_strip.py <video> --config work/config/motion.json [--clip NAME] --out <dir> [--every 3]
  motion_strip.py <video> --windows 100-124,300-330 --out <dir>

Windows are composition frames. With --clip, the video is that test clip, so its `from` is subtracted.
Without --clip, every entry of the config's "transitions" is used (final QA, on the delivered video).
Writes <dir>/<label>_NN.jpg (6 x 4 tiles, frame number and time burned in) and prints their paths.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys

COLS, ROWS = 6, 4
TILE_W = 270


def parse_windows(text: str) -> list[tuple[str, int, int]]:
    out = []
    for part in filter(None, (p.strip() for p in text.split(","))):
        m = re.fullmatch(r"(\d+)-(\d+)", part)
        if not m or int(m[2]) < int(m[1]):
            raise ValueError(f"bad window {part!r}: use from-to in frames")
        out.append((f"f{m[1]}-{m[2]}", int(m[1]), int(m[2])))
    return out


def beat_picks(first: int, last: int, cues: list[int], after_cue: int) -> list[int]:
    """The frames that show a beat: its middle one, plus one after each cue (once the entrance has landed)."""
    picks = {(first + last) // 2}
    picks.update(min(c + after_cue, last) for c in cues if first <= c <= last)
    return sorted(picks)


def slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-") or "window"


def windows_from_config(cfg: dict, clip: str | None) -> tuple[list[tuple[str, int, int]], int]:
    """(windows in composition frames, offset of the video's first frame)."""
    if clip is None:
        items, offset = cfg.get("transitions", []), 0
    else:
        found = [c for c in cfg.get("clips", []) if c["name"] == clip]
        if not found:
            raise ValueError(f"no clip {clip!r} in the config")
        items, offset = found[0].get("strips", []), int(found[0]["from"])
    windows = [(w["name"], int(w["from"]), int(w["to"])) for w in items]
    if not windows:
        raise ValueError("no strip windows: a motion strip must cover every transition and camera move")
    return windows, offset


def sheet_count(first: int, last: int, every: int) -> int:
    frames = (last - first) // every + 1
    return math.ceil(frames / (COLS * ROWS))


def ffmpeg_filter(first: int, last: int, offset: int, every: int, fps: float) -> str:
    """first/last are composition frames; offset is the composition frame of the video's frame 0."""
    a, b = first - offset, last - offset
    label = f"f%{{eif\\:n+{offset}\\:d}}  %{{eif\\:trunc((n+{offset})/{fps:g})\\:d}}s"
    return (
        f"drawtext=text='{label}':x=8:y=h-th-10:fontsize=h/26:fontcolor=white:box=1:boxcolor=black@0.65,"
        f"select='between(n\\,{a}\\,{b})*not(mod(n-{a}\\,{every}))',"
        f"scale={TILE_W}:-2,tile={COLS}x{ROWS}:padding=6:color=0x777777"
    )


def video_info(path: str) -> tuple[float, int]:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
         "-show_entries", "stream=r_frame_rate,nb_read_packets", "-of", "json", path])
    stream = json.loads(out)["streams"][0]
    num, den = stream["r_frame_rate"].split("/")
    return int(num) / int(den), int(stream["nb_read_packets"])


def strips(video: str, windows: list[tuple[str, int, int]], offset: int, every: int, out_dir: str) -> list[str]:
    fps, total = video_info(video)
    os.makedirs(out_dir, exist_ok=True)
    made = []
    for name, first, last in windows:
        if first - offset < 0 or last - offset >= total:
            raise ValueError(f"window {name!r} ({first}-{last}) is outside the video (frames {offset}-{offset + total - 1})")
        pattern = os.path.join(out_dir, f"{slug(name)}_%02d.jpg")
        subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", video, "-vf", ffmpeg_filter(first, last, offset, every, fps),
             "-fps_mode", "passthrough", "-q:v", "4", pattern], check=True)
        made += [pattern % (i + 1) for i in range(sheet_count(first, last, every))]
    missing = [p for p in made if not os.path.isfile(p)]
    if missing:
        raise RuntimeError(f"strips not written: {missing}")
    return made


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--config")
    ap.add_argument("--clip")
    ap.add_argument("--windows")
    ap.add_argument("--out", required=True)
    ap.add_argument("--every", type=int, default=3)
    args = ap.parse_args(argv)
    if bool(args.config) == bool(args.windows):
        ap.error("give either --config or --windows")
    if args.every < 1:
        ap.error("--every must be 1 or more")
    try:
        if args.windows:
            windows, offset = parse_windows(args.windows), 0
        else:
            with open(args.config, encoding="utf-8") as f:
                windows, offset = windows_from_config(json.load(f), args.clip)
        for path in strips(args.video, windows, offset, args.every, args.out):
            print(path)
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as e:
        print(f"motion_strip: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
