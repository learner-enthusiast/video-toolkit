#!/usr/bin/env python3
"""Fill check (pipeline/video-inspect.md): is each FULL beat actually full? Pixel maths only, no model.

usage (from work/):
  fill_check.py <video> --config config/motion.json [--out qa/fill_check.json]     (final QA)
  fill_check.py --config config/motion.json --clips-dir qa/motion [--out ...]      (motion tests)

The config's "full_beats": [{"id": "B03", "from": 90, "to": 240, "cues": [96, 150]}] are composition frames.
Per beat it samples the middle frame and one after each cue, removes the brand's background and grid, and measures
the content inside the FULL safe area. Thresholds: tools/qa/fill_check.json; the config's "fill" object overrides.
A frame is 1080x1920 px here whatever the video's size. Exit 0 = ran (flags included), 1 = flags with --strict,
2 = could not run.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

import numpy as np

TOOLS = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(TOOLS))
from tools.motion.motion_strip import beat_picks, video_info  # noqa: E402

W, H = 1080, 1920


def thresholds(overrides: dict | None = None) -> dict:
    with open(os.path.join(TOOLS, "qa", "fill_check.json"), encoding="utf-8") as f:
        t = json.load(f)
    unknown = set(overrides or {}) - set(t)
    if unknown:
        raise ValueError(f"unknown fill setting(s): {sorted(unknown)}")
    return {**t, **(overrides or {})}


def _rgb(hex_colour: str) -> np.ndarray:
    n = int(hex_colour.lstrip("#"), 16)
    return np.array([(n >> 16) & 255, (n >> 8) & 255, n & 255], dtype=np.float32)


def background_colours(brand: int) -> np.ndarray:
    """Every colour that is the brand's empty page: the background, its grid lines and the blends between them
    (and, on a scanline brand, their darkened copies)."""
    path = os.path.join(TOOLS, "..", "components", "code", "themes", f"brand{brand}.ts")
    with open(path, encoding="utf-8") as f:
        src = f.read()
    found = {k: re.search(rf"^\s*{k}:\s*'(#[0-9A-Fa-f]{{6}})'", src, re.M) for k in ("bg", "grid")}
    if not all(found.values()):
        raise ValueError(f"no bg / grid colour in {path}")
    bg, grid = _rgb(found["bg"][1]), _rgb(found["grid"][1])
    shades = (1.0, 0.89, 0.78, 0.66, 0.55) if "scanlines" in src else (1.0,)
    return np.array([(bg + (grid - bg) * a) * k for a in np.linspace(0, 1, 6) for k in shades], dtype=np.float32)


def content_mask(rgb: np.ndarray, background: np.ndarray, tolerance: float) -> np.ndarray:
    px = rgb.astype(np.float32)
    empty = np.zeros(px.shape[:2], dtype=bool)
    for colour in background:
        empty |= np.abs(px - colour).max(axis=2) <= tolerance
    return ~empty


def measure(frame: np.ndarray, background: np.ndarray, t: dict) -> dict:
    """Content bbox, height share, area share and the tallest empty band inside the safe area of a 1080x1920 frame.
    Rows in ignore_bands (captions) are neither content nor empty space."""
    s = t["safe"]
    mask = content_mask(frame[s["y"]:s["y"] + s["h"], s["x"]:s["x"] + s["w"]], background, t["tolerance"])
    used = np.ones(s["h"], dtype=bool)
    for band in t["ignore_bands"]:
        used[max(0, band["y"] - s["y"]):max(0, band["y"] + band["h"] - s["y"])] = False
    mask &= used[:, None]
    rows = mask.sum(axis=1) >= t["min_row_px"]

    longest, run, run_start, best = 0, 0, 0, None
    for y in range(s["h"]):
        if not used[y]:
            continue
        if rows[y]:
            run = 0
            continue
        if run == 0:
            run_start = y
        run += 1
        if run > longest:
            longest, best = run, [s["y"] + run_start, s["y"] + y]

    cell = t["cell_px"]
    occupied = total = 0
    for y in range(0, s["h"], cell):
        live = used[y:y + cell]
        if not live.any():
            continue
        for x in range(0, s["w"], cell):
            block = mask[y:y + cell, x:x + cell][live]
            total += 1
            occupied += bool(block.mean() >= t["min_cell_frac"])

    ys = np.flatnonzero(rows)
    if ys.size:
        xs = np.flatnonzero(mask[ys].any(axis=0))
        bbox = [int(s["x"] + xs[0]), int(s["y"] + ys[0]), int(xs[-1] - xs[0] + 1), int(ys[-1] - ys[0] + 1)]
    else:
        bbox = None
    return {
        "bbox": bbox,
        "height_frac": round(bbox[3] / s["h"], 3) if bbox else 0.0,
        "area_frac": round(occupied / total, 3) if total else 0.0,
        "empty_band_px": int(longest),
        "empty_band": best,
    }


def judge(samples: list[dict], t: dict) -> tuple[list[str], dict]:
    """(reasons, worst numbers). One failing sample flags the beat."""
    h = min(samples, key=lambda x: x["height_frac"])
    a = min(samples, key=lambda x: x["area_frac"])
    b = max(samples, key=lambda x: x["empty_band_px"])
    reasons = []
    if h["height_frac"] < t["min_height_frac"]:
        reasons.append(f"height {h['height_frac']:.0%} < {t['min_height_frac']:.0%} (f{h['f']})")
    if a["area_frac"] < t["min_area_frac"]:
        reasons.append(f"area {a['area_frac']:.0%} < {t['min_area_frac']:.0%} (f{a['f']})")
    if b["empty_band_px"] > t["max_empty_band_px"]:
        reasons.append(f"empty band {b['empty_band_px']} px, y {b['empty_band'][0]}-{b['empty_band'][1]} (f{b['f']})")
    return reasons, {"height_frac": h["height_frac"], "area_frac": a["area_frac"], "empty_band_px": b["empty_band_px"]}


def read_frames(video: str, indexes: list[int]) -> list[np.ndarray]:
    """the video's frames at these 0-based indexes (ascending), scaled to 1080x1920 RGB"""
    pick = "+".join(f"eq(n\\,{i})" for i in indexes)
    raw = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-vf", f"select='{pick}',scale={W}:{H}",
         "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    size = W * H * 3
    if len(raw) != size * len(indexes):
        raise RuntimeError(f"{video}: expected {len(indexes)} frames, got {len(raw) // size}")
    return [np.frombuffer(raw, np.uint8, size, i * size).reshape(H, W, 3) for i in range(len(indexes))]


def check(beats: list[dict], sources: list[tuple[str, int]], brand: int, t: dict) -> dict:
    """sources: (video, composition frame of its first frame). A beat no source covers is reported, never passed."""
    background = background_colours(brand)
    samples: dict[str, dict[int, dict]] = {b["id"]: {} for b in beats}
    for video, offset in sources:
        _, total = video_info(video)
        wanted = [(b["id"], f) for b in beats
                  for f in beat_picks(int(b["from"]), int(b["to"]), [int(c) for c in b.get("cues", [])], t["after_cue_frames"])
                  if 0 <= f - offset < total and f not in samples[b["id"]]]
        if not wanted:
            continue
        indexes = sorted({f - offset for _, f in wanted})
        measured = {i: measure(frame, background, t) for i, frame in zip(indexes, read_frames(video, indexes))}
        for beat_id, f in wanted:
            samples[beat_id][f] = {"f": f, **measured[f - offset]}
    out = []
    for b in beats:
        got = [samples[b["id"]][f] for f in sorted(samples[b["id"]])]
        if not got:
            out.append({"id": b["id"], "flagged": True, "reasons": ["not sampled: no video covers this beat"], "worst": None, "frames": []})
            continue
        reasons, worst = judge(got, t)
        out.append({"id": b["id"], "flagged": bool(reasons), "reasons": reasons, "worst": worst, "frames": got})
    return {"brand": brand, "thresholds": t, "flagged": [b["id"] for b in out if b["flagged"]], "beats": out}


def brand_for(config_path: str, cfg: dict, arg: int | None) -> int:
    """--brand, else the config's "brand", else REMOTION_BRAND in <work>/remotion/.env, else 1"""
    if arg or cfg.get("brand"):
        return int(arg or cfg["brand"])
    env = os.path.join(os.path.dirname(os.path.abspath(config_path)), "..", "remotion", ".env")
    if os.path.isfile(env):
        with open(env, encoding="utf-8") as f:
            m = re.search(r"^REMOTION_BRAND=(\d)", f.read(), re.M)
        if m:
            return int(m[1])
    return 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?")
    ap.add_argument("--config", required=True)
    ap.add_argument("--clips-dir")
    ap.add_argument("--out", default="qa/fill_check.json")
    ap.add_argument("--brand", type=int, choices=(1, 2, 3))
    ap.add_argument("--strict", action="store_true", help="exit 1 when a beat is flagged")
    args = ap.parse_args(argv)
    if bool(args.video) == bool(args.clips_dir):
        ap.error("give either a video or --clips-dir")
    try:
        with open(args.config, encoding="utf-8") as f:
            cfg = json.load(f)
        beats = cfg.get("full_beats", [])
        if not beats:
            raise ValueError('no "full_beats" in the config')
        if args.video:
            sources = [(args.video, 0)]
        else:
            sources = [(os.path.join(args.clips_dir, f"{c['name']}.mp4"), int(c["from"])) for c in cfg.get("clips", [])]
            sources = [s for s in sources if os.path.isfile(s[0])]
        report = check(beats, sources, brand_for(args.config, cfg, args.brand), thresholds(cfg.get("fill")))
    except (ValueError, RuntimeError, KeyError, OSError, subprocess.CalledProcessError) as e:
        print(f"fill_check: {e}", file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    for b in report["beats"]:
        if b["flagged"]:
            print(f"FILL FLAG {b['id']}: {'; '.join(b['reasons'])}")
    print(f"fill_check: {len(report['flagged'])}/{len(report['beats'])} FULL beats flagged -> {args.out}")
    return 1 if args.strict and report["flagged"] else 0


if __name__ == "__main__":
    sys.exit(main())
