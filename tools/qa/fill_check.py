#!/usr/bin/env python3
"""Fill check (pipeline/video-inspect.md): is each FULL beat actually full? Pixel maths only, no model.

usage (from work/):
  fill_check.py <video> --config config/motion.json [--out qa/fill_check.json]     (final QA)
  fill_check.py --config config/motion.json --clips-dir qa/motion [--out ...]      (motion tests)
  add --remotion remotion (or --boxes <file>) for the two box checks

The config's "full_beats": [{"id": "B03", "from": 90, "to": 240, "cues": [96, 150]}] are composition frames.
Per beat it samples the middle frame and one after each cue, removes the brand's background and grid, and measures
the content inside the FULL safe area. Thresholds: tools/qa/fill_check.json; the config's "fill" object overrides.
"geometry_beats" (SPLIT and hook beats, same shape, or {"id", "comp", "frames": [..]}) get the geometry lint,
as do the FULL beats and frame 0 of the clip starting at 0 (tools/qa/geometry.py; needs --remotion or --boxes).
Box checks use the on-screen rects components mark with fillBox() (layout_boxes.mjs, no image reading):
(a) at each of a beat's "payoff_cues" a visible payoff box lies wholly inside the FULL safe area;
(b) no key or payoff box overlaps the caption band (ignore_bands). A beat's composition is its "comp", else the
config's "comp", else the covering clip's.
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
import tempfile

import numpy as np

TOOLS = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(TOOLS))
from tools.motion.motion_strip import beat_picks, video_info  # noqa: E402
from tools.qa import geometry  # noqa: E402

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


def judge_boxes(beat: dict, by_frame: dict[int, list | None], t: dict) -> tuple[list[str], dict]:
    """(reasons, what ran). `by_frame`: composition frame -> marked boxes, None where no probe answered."""
    cues = [int(c) for c in beat.get("payoff_cues", [])]
    reasons: list[str] = []
    safe, tol = t["safe"], t["band_tolerance_px"]
    for cue in cues:
        boxes = by_frame.get(cue)
        if boxes is None:
            reasons.append(f"payoff not checked at f{cue}: no boxes")
            continue
        payoffs = [b for b in boxes if b["kind"] == "payoff" and b["opacity"] >= t["payoff_min_opacity"]]
        if not payoffs:
            reasons.append(f"payoff not on screen at its cue (f{cue})")
        elif not any(b["x"] >= safe["x"] - tol and b["y"] >= safe["y"] - tol and b["x"] + b["w"] <= safe["x"] + safe["w"] + tol
                     and b["y"] + b["h"] <= safe["y"] + safe["h"] + tol for b in payoffs):
            b = payoffs[0]
            reasons.append(f"payoff outside the camera view at its cue (f{cue}): {b['id']} x {b['x']}-{b['x'] + b['w']}, y {b['y']}-{b['y'] + b['h']}")
    worst: dict[str, tuple[int, int, dict]] = {}
    for frame, boxes in sorted(by_frame.items()):
        for b in boxes or []:
            if b["opacity"] < t["band_min_opacity"] or b["w"] <= 0 or b["x"] >= W or b["x"] + b["w"] <= 0:
                continue
            for band in t["ignore_bands"]:
                overlap = min(b["y"] + b["h"], band["y"] + band["h"]) - max(b["y"], band["y"])
                if overlap > tol and overlap > worst.get(b["id"], (0,))[0]:
                    worst[b["id"]] = (overlap, frame, b)
    for ident, (overlap, frame, b) in sorted(worst.items(), key=lambda kv: -kv[1][0]):
        reasons.append(f"key content in the caption band: {ident} y {b['y']}-{b['y'] + b['h']}, {overlap} px in (f{frame})")
    marked = any(by_frame.get(f) for f in by_frame)
    ran = {"payoff": "checked" if cues else "no payoff_cues listed", "caption_band": "checked" if marked else "no marked boxes"}
    return reasons, ran


def probe_boxes(remotion: str, jobs: list[dict]) -> dict:
    """render the sampled frames through the probe and return {"comp:frame": boxes}"""
    with tempfile.TemporaryDirectory() as tmp:
        asked, got = os.path.join(tmp, "jobs.json"), os.path.join(tmp, "boxes.json")
        with open(asked, "w", encoding="utf-8") as f:
            json.dump(jobs, f)
        script = os.path.join(TOOLS, "qa", "layout_boxes.mjs")
        # gpu-run + the pinned GL backend, like every render (pipeline/gpu.md)
        run = f'. "{TOOLS}/jobs/gl_env.sh"; export REMOTION_GL; exec gpu-run node "$0" "$@"'
        subprocess.run(["bash", "-c", run, script, os.path.abspath(remotion), asked, got], check=True,
                       cwd=os.path.abspath(remotion), stdin=subprocess.DEVNULL)
        with open(got, encoding="utf-8") as f:
            return json.load(f)


def box_frames(beat: dict, t: dict) -> list[int]:
    first, last = int(beat["from"]), int(beat["to"])
    picks = set(beat_picks(first, last, [int(c) for c in beat.get("cues", [])], t["after_cue_frames"]))
    return sorted(picks | {int(c) for c in beat.get("payoff_cues", [])})


def beat_comp(beat: dict, cfg: dict) -> str:
    comp = beat.get("comp") or cfg.get("comp")
    if not comp:
        covering = [c for c in cfg.get("clips", []) if c.get("comp") and int(c["from"]) <= int(beat["from"]) <= int(c.get("to", 10 ** 9))]
        comp = covering[0]["comp"] if covering else None
    if not comp:
        raise ValueError(f'beat {beat["id"]}: no "comp" (on the beat, in the config, or on a clip covering it)')
    return comp


def add_box_checks(report: dict, cfg: dict, boxes: dict | None, t: dict) -> None:
    """merge (a) and (b) into the pixel report; with no boxes, a beat that lists a payoff is flagged, never passed"""
    report["box_checks"] = "run" if boxes is not None else "not run"
    for beat, row in zip(cfg["full_beats"], report["beats"]):
        by_frame = {f: (boxes or {}).get(f"{beat_comp(beat, cfg)}:{f}") for f in box_frames(beat, t)} if boxes is not None else \
            {int(c): None for c in beat.get("payoff_cues", [])}
        reasons, ran = judge_boxes(beat, by_frame, t)
        row["box_checks"] = ran
        row["reasons"] += reasons
        row["flagged"] = bool(row["reasons"])
    report["flagged"] = [b["id"] for b in report["beats"] if b["flagged"]]


def geometry_frames(beat: dict, t: dict) -> list[int]:
    """listed frames, else the box frames (middle, after each cue) plus the last frame before the exit"""
    if beat.get("frames"):
        return [int(f) for f in beat["frames"]]
    last = max(int(beat["from"]), int(beat["to"]) - int(t.get("last_frame_margin", 8)))
    return sorted(set(box_frames(beat, t)) | {last})


def project_ids(config_path: str) -> set[str] | None:
    """cue ids (B07) from script.md and Creative-take ids (CT3) from work/storyboard.md; None = no script found"""
    work = os.path.dirname(os.path.dirname(os.path.abspath(config_path)))
    script = os.path.join(os.path.dirname(work), "script.md")
    if not os.path.isfile(script):
        return None
    from tools.script_beats import parse_beats
    with open(script, encoding="utf-8") as f:
        ids = {b["id"] for b in parse_beats(f.read()) if b.get("id")}
    board = os.path.join(work, "storyboard.md")
    if os.path.isfile(board):
        with open(board, encoding="utf-8") as f:
            take = f.read().split("## Creative take", 1)
        if len(take) == 2:
            ids |= {f"CT{n}" for n in re.findall(r"^\|\s*(\d+)\s*\|", take[1].split("\n## ", 1)[0], re.M)}
    return ids


def project_captures(config_path: str) -> dict:
    """work/captures.json by file name and by path (pipeline/fill-check.md, Captures)"""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(config_path))), "captures.json")
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        entries = json.load(f).get("captures", [])
    out = {}
    for e in entries:
        out[e["file"]] = e
        out[os.path.basename(e["file"])] = e
    return out


def box_jobs(cfg: dict, t: dict) -> list[dict]:
    """every (composition, frame) the box checks and the geometry lint need, once each"""
    wanted = {(beat_comp(b, cfg), f) for b in cfg.get("full_beats", []) for f in box_frames(b, t)}
    wanted |= {(beat_comp(b, cfg), f) for b in geometry.geometry_beats(cfg) for f in geometry_frames(b, t)}
    return [{"comp": c, "frame": f} for c, f in sorted(wanted)]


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
    ap.add_argument("--remotion", help="the project's work/remotion: measure the marked boxes there")
    ap.add_argument("--boxes", help="boxes already measured by layout_boxes.mjs")
    ap.add_argument("--out", default="qa/fill_check.json")
    ap.add_argument("--brand", type=int, choices=(1, 2, 3, 4))
    ap.add_argument("--strict", action="store_true", help="exit 1 when a beat is flagged")
    ap.add_argument("--quiet", action="store_true", help="print only flag lines (nothing on a pass)")
    args = ap.parse_args(argv)
    if bool(args.video) == bool(args.clips_dir):
        ap.error("give either a video or --clips-dir")
    try:
        with open(args.config, encoding="utf-8") as f:
            cfg = json.load(f)
        beats = cfg.get("full_beats", [])
        if not beats and not geometry.geometry_beats(cfg):
            raise ValueError('no "full_beats" or "geometry_beats" in the config')
        if args.video:
            sources = [(args.video, 0)]
        else:
            sources = [(os.path.join(args.clips_dir, f"{c['name']}.mp4"), int(c["from"])) for c in cfg.get("clips", [])]
            sources = [s for s in sources if os.path.isfile(s[0])]
        t = thresholds(cfg.get("fill"))
        report = check(beats, sources, brand_for(args.config, cfg, args.brand), t)
        boxes = None
        if args.boxes:
            with open(args.boxes, encoding="utf-8") as f:
                boxes = json.load(f)
        elif args.remotion:
            boxes = probe_boxes(args.remotion, box_jobs(cfg, t))
        add_box_checks(report, {**cfg, "full_beats": beats}, boxes, t)
        if boxes is not None:
            caps = project_captures(args.config)
            report["geometry"] = geometry.check_geometry(geometry.geometry_beats(cfg), lambda b: geometry_frames(b, t),
                                                         lambda b: beat_comp(b, cfg), boxes, t, project_ids(args.config),
                                                         caps)
    except (ValueError, RuntimeError, KeyError, OSError, subprocess.CalledProcessError) as e:
        print(f"fill_check: {e}", file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    for b in report["beats"]:
        if b["flagged"]:
            print(f"FILL FLAG {b['id']}: {'; '.join(b['reasons'])}")
    say = (lambda *_: None) if args.quiet else print
    if report["box_checks"] != "run":
        say("fill_check: box checks NOT RUN (give --remotion or --boxes)")
    else:
        for b in report["beats"]:
            skipped = [f"{k}: {v}" for k, v in b["box_checks"].items() if v != "checked"]
            if skipped:
                say(f"fill_check: {b['id']} {'; '.join(skipped)}")
    lint = report.get("geometry")
    if lint is None:
        say("fill_check: geometry lint NOT RUN (give --remotion or --boxes)")
    else:
        for row in lint["beats"]:
            for flag in row["flags"]:
                print(f"GEOM FLAG {row['id']}: {flag}")
            if not row["marked"]:
                say(f"fill_check: {row['id']} geometry: no marked chrome")
        say(f"fill_check: geometry {len(lint['flagged'])}/{len(lint['beats'])} beats flagged")
    say(f"fill_check: {len(report['flagged'])}/{len(report['beats'])} FULL beats flagged -> {args.out}")
    return 1 if args.strict and (report["flagged"] or (lint and lint["flagged"])) else 0


if __name__ == "__main__":
    sys.exit(main())
