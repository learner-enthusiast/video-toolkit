#!/usr/bin/env python3
"""Segment cache for render fix loops (render_chain.sh --segments, pipeline/render.md).

plan   <segdir> <frames> <fps> [timeline.json]  -> writes <segdir>/plan.json, prints "from to" per segment.
       Cuts at beat starts from timeline.json into ~20-30 s ranges (fixed ~25 s cuts without a timeline,
       or when the timeline's length doesn't match the comp's, e.g. a trailer). Removes cached files whose
       range is not in the new plan.
dirty  <segdir> <timeline.json> <B03,B07,...>   -> prints "from to" of every segment a beat overlaps.
diff   <a.png> <b.png>                          -> prints the share of pixels (0-1) that differ by > 32/255.
frames <video>                                  -> prints the decoded frame count (ffprobe -count_frames).
"""
import json
import os
import re
import subprocess
import sys

MIN_S, MAX_S, FIXED_S = 20, 30, 25
DIFF_LEVEL = 32
END_SLACK_S = 10   # a comp may add an end card past the timeline's last word


def beat_starts(timeline, frames, fps):
    with open(timeline) as f:
        t = json.load(f)
    total = t.get("total") or 0
    if not (frames - END_SLACK_S * fps <= total <= frames):
        return None, t
    words, starts = t["words"], []
    for b in t.get("beats", []):
        first = b["words"][0]
        if 0 <= first < len(words):
            starts.append((b["id"], int(words[first]["s"])))
    return sorted(starts, key=lambda x: x[1]), t


def plan_ranges(frames, fps, starts):
    lo, hi, fixed = MIN_S * fps, MAX_S * fps, FIXED_S * fps
    cuts = sorted({s for _, s in starts or [] if 0 < s < frames})
    ranges, a = [], 0
    while a < frames:
        # the latest beat start inside [a+lo, a+hi]; else a fixed cut
        inside = [c for c in cuts if a + lo <= c <= a + hi]
        b = inside[-1] if inside else min(a + fixed, frames)
        if frames - b < lo // 2:   # don't leave a tiny last segment
            b = frames
        ranges.append((a, b - 1))
        a = b
    return ranges


def cmd_plan(segdir, frames, fps, timeline=None):
    frames, fps = int(frames), round(float(fps))
    starts = None
    if timeline and os.path.isfile(timeline):
        starts, _ = beat_starts(timeline, frames, fps)
    ranges = plan_ranges(frames, fps, starts)
    os.makedirs(segdir, exist_ok=True)
    keep = {f"{a}-{b}.mov" for a, b in ranges}
    for name in os.listdir(segdir):
        if re.fullmatch(r"\d+-\d+\.mov", name) and name not in keep:
            os.remove(os.path.join(segdir, name))
    with open(os.path.join(segdir, "plan.json"), "w") as f:
        json.dump({"frames": frames, "fps": fps, "by_beats": bool(starts), "ranges": ranges}, f)
    for a, b in ranges:
        print(a, b)


def cmd_dirty(segdir, timeline, beats):
    with open(os.path.join(segdir, "plan.json")) as f:
        plan = json.load(f)
    starts, _ = beat_starts(timeline, plan["frames"], plan["fps"]) if os.path.isfile(timeline) else (None, None)
    if not starts:
        sys.exit(f"segments.py: no beat frames for this comp in {timeline}; render it whole")
    want = {b.strip() for b in beats.split(",") if b.strip()}
    bounds = {bid: (s, (starts[i + 1][1] - 1) if i + 1 < len(starts) else plan["frames"] - 1)
              for i, (bid, s) in enumerate(starts)}
    unknown = want - bounds.keys()
    if unknown:
        sys.exit(f"segments.py: unknown beat(s) {sorted(unknown)}")
    for a, b in plan["ranges"]:
        if any(s <= b and e >= a for bid, (s, e) in bounds.items() if bid in want):
            print(a, b)


def cmd_diff(a, b):
    graph = ("[0:v]format=rgb24[a];[1:v]format=rgb24[b0];[b0][a]scale2ref[b][a2];"
             f"[a2][b]blend=all_mode=difference,format=gray,lut=y='gt(val,{DIFF_LEVEL})*255',"
             "signalstats,metadata=print:key=lavfi.signalstats.YAVG")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", a, "-i", b, "-filter_complex", graph,
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"YAVG=([\d.]+)", r.stderr)
    if r.returncode or not m:
        sys.exit(f"segments.py: diff failed for {a} {b}")
    print(f"{float(m[-1]) / 255:.5f}")


def cmd_frames(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_frames", "-of", "csv=p=0", video], capture_output=True, text=True)
    print(r.stdout.strip() or 0)


if __name__ == "__main__":
    cmds = {"plan": cmd_plan, "dirty": cmd_dirty, "diff": cmd_diff, "frames": cmd_frames}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
