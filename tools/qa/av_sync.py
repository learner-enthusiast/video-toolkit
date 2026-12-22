"""Lip sync of a deliverable against the rough cut (cut picture + cut voice, in sync by construction).

Picture: at points spread over the video, the face in the output is registered to the rough cut (so any
crop or zoom works) and looked up in EVERY rough-cut frame. Voice: envelope cross-correlation.
A/V offset = picture lag - voice lag, in frames (+ = picture ahead of the voice). It must be 0 ±1.
Too few readable points is a FAIL too: an unmeasured video never passes.

usage (from work/): vt-python tools/qa/av_sync.py ../out/<name>_9x16.mp4
trailer:            vt-python tools/qa/av_sync.py ../out/<name>_trailer_9x16.mp4 --ranges remotion/public/data/trailer_ranges.json
every deliverable:  vt-python tools/qa/av_sync.py --project ..
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

FPS, W, H, SR = 30, 270, 480, 16000
HOP = 160  # 10 ms audio envelope


def frames(path):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-vf", f"scale={W}:{H}", "-pix_fmt", "gray",
           "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)


def audio(path):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(cmd, check=True, capture_output=True).stdout, np.float32)
    n = len(x) // HOP
    return np.log(np.sqrt((x[:n * HOP].reshape(n, HOP).astype(np.float64) ** 2).mean(1)) + 1e-4)


def as_delivered(ref, env, ranges=None, speed=1.0):
    """The rough cut rearranged the way the deliverable plays it (trailer ranges, then a speed), so that
    output frame k should be reference frame k. `ranges`: [[from, to]] in rough-cut frames."""
    per = SR / HOP / FPS
    if ranges:
        keep = [(a, min(b, len(ref))) for a, b in ranges if a < len(ref)]
        env = np.concatenate([env[int(a * per):int(b * per)] for a, b in keep])
        ref = np.concatenate([ref[a:b] for a, b in keep])
    if speed != 1:
        ref = ref[np.minimum((np.arange(int(len(ref) / speed)) * speed).round().astype(int), len(ref) - 1)]
        env = np.interp(np.arange(int(len(env) / speed)) * speed, np.arange(len(env)), env)
    return ref, env


def load_ranges(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    data = data.get("ranges", data) if isinstance(data, dict) else data
    return [(int(r["from"]), int(r["to"])) if isinstance(r, dict) else (int(r[0]), int(r[1])) for r in data]


def voice_lag(out_env, ref_env, at, seconds=4.0, reach=30):
    """Frames the output voice is LATE against the rough cut (negative = early), or None if unreadable."""
    per = SR / HOP / FPS  # envelope steps per frame
    n = int(seconds * SR / HOP)
    a = max(0, int(at * per) - n // 2)
    b = a
    o = out_env[a:a + n]
    best = (-2.0, 0)
    for step in range(-int(reach * per), int(reach * per) + 1):
        if b - step < 0:
            continue
        r = ref_env[b - step:b - step + len(o)]
        m = min(len(o), len(r))
        if m < n // 2 or np.std(o[:m]) < 1e-3 or np.std(r[:m]) < 1e-3:
            continue
        c = float(np.corrcoef(o[:m], r[:m])[0, 1])
        if c > best[0]:
            best = (c, step)
    return (round(best[1] / per, 1), round(best[0], 2)) if best[0] > 0.5 else None


def distances(ref, out, mask):
    """Mean pixel distance of the output face region to each rough-cut frame's, with brightness and contrast
    normalised: a dimmed head (SPLIT inset) otherwise matches a flat, wrong frame best."""
    o = out[mask].astype(np.float32)
    o -= o.mean()
    o /= o.std() + 1e-6
    d = np.empty(len(ref), np.float32)
    for i in range(0, len(ref), 1000):  # in chunks: the whole cut at once is gigabytes of floats
        r = ref[i:i + 1000][:, mask].astype(np.float32)
        r -= r.mean(1, keepdims=True)
        r /= r.std(1, keepdims=True) + 1e-6
        d[i:i + 1000] = np.abs(r - o).mean(1)
    return d


class Picture:
    def __init__(self, ref):
        import cv2
        self.cv2, self.ref = cv2, ref
        self.sift = cv2.SIFT_create(contrastThreshold=0.02)
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision
        self.mp = mp
        model = os.path.expanduser("~/.cache/mediapipe/blaze_face_short_range.tflite")  # as tools/compose/face_track.py
        self.face = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
            base_options=BaseOptions(model_asset_path=model), min_detection_confidence=0.5))

    def face_box(self, gray):
        rgb = np.ascontiguousarray(np.repeat(gray[:, :, None], 3, axis=2))
        found = self.face.detect(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)).detections
        if not found:
            return None
        b = max(found, key=lambda d: d.bounding_box.width).bounding_box
        return max(0, b.origin_x), max(0, b.origin_y), b.width, b.height

    def affine(self, out, ref):
        """Output -> rough-cut coordinates (the head is a crop / zoom of it), or None when no face is on screen."""
        cv2 = self.cv2
        ko, do = self.sift.detectAndCompute(out, None)
        kr, dr = self.sift.detectAndCompute(ref, None)
        if do is None or dr is None or len(kr) < 2:
            return None
        good = [m for m, n in (p for p in cv2.BFMatcher().knnMatch(do, dr, k=2) if len(p) == 2) if m.distance < 0.75 * n.distance]
        if len(good) < 10:
            return None
        src = np.float32([ko[m.queryIdx].pt for m in good])
        dst = np.float32([kr[m.trainIdx].pt for m in good])
        M, inl = cv2.estimateAffinePartial2D(src, dst, ransacReprojThreshold=2.0)
        if M is None or inl.sum() < 10:
            return None
        scale = float(np.hypot(M[0, 0], M[0, 1]))
        angle = abs(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))))
        return M if 0.3 < scale < 3 and angle < 3 else None

    def lag(self, out, expect):
        """(lag frames, contrast) of the output frame against every rough-cut frame; None when unreadable."""
        cv2 = self.cv2
        ref = self.ref[expect]
        M = self.affine(out, ref)
        if M is None:
            return None
        box = self.face_box(ref)
        if box is None:
            return None
        x, y, w, h = box
        warped = cv2.warpAffine(out, M, (W, H))
        valid = cv2.erode(cv2.warpAffine(np.full(out.shape, 255, np.uint8), M, (W, H)), np.ones((5, 5), np.uint8)) > 250
        y0, y1, x0, x1 = y, min(H, int(y + 1.15 * h)), x, min(W, x + w)
        mask = valid[y0:y1, x0:x1]
        if mask.mean() < 0.7:
            return None
        d = distances(self.ref[:, y0:y1, x0:x1], warped[y0:y1, x0:x1], mask)
        best = int(d.argmin())
        # still head: frames a few steps away look the same, so the lag says nothing
        near = [d[j] for j in (best - 4, best + 4) if 0 <= j < len(d)]
        contrast = float(min(near) / (d[best] + 1e-6)) if near else 1.0
        return best - expect, contrast


def confirmed_lag(pic, out, f, lag, end, min_contrast):
    """An off point, read again on the frames around it: a real shift persists there, a false match on a
    nearly still head does not. The median of all readings; the first one stands when under 3 neighbours read."""
    near = []
    for g in (f - 6, f - 3, f + 3, f + 6):
        p = pic.lag(out[g], g) if 0 <= g < end else None
        if p is not None and p[1] >= min_contrast:
            near.append(p[0])
    return int(round(float(np.median(near + [lag])))) if len(near) >= 3 else lag


def measured_end(out_len, ref_len, hold_from=None):
    """Output frames readable for lip sync: none from a declared end hold on (10 s of it at most).
    The hold is a still under the end card: "hold_from" (output frame) on that output in
    work/config/render_chain.json."""
    end = min(out_len, ref_len)
    return end if hold_from is None else min(end, max(int(hold_from), out_len - 10 * FPS))


def hold_windows(ref_path):
    """Output-frame windows of the frozen hold frames render_cut.py inserts (work/holds.json next to the
    rough cut's out/). The head is a still there, so a lip-sync lag read inside one is ambiguous."""
    path = os.path.join(os.path.dirname(os.path.abspath(ref_path)), "..", "work", "holds.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        k = float(data.get("speed") or 1)
        wins, added = [], 0
        for at, n in data.get("holds_1x_frames", []):
            start = (at + added) / k
            wins.append((start - 1, start + n / k + 1))
            added += n
        return wins
    except (OSError, ValueError, TypeError):
        return []


def measure(video, ref_path, ranges=None, speed=1.0, step=2.0, min_contrast=1.06, hold_from=None):
    out, out_env = frames(video), audio(video)
    holds = [] if ranges else hold_windows(ref_path)
    ref, ref_env = as_delivered(frames(ref_path), audio(ref_path), ranges, speed)
    pic, points = Picture(ref), []
    end = measured_end(len(out), len(ref), hold_from)
    every = max(1, min(int(step * FPS), end // 6 or 1))
    for f in range(every // 2, end, every):
        if any(a <= f <= b for a, b in holds):
            continue
        p = pic.lag(out[f], f)
        if p is None or p[1] < min_contrast:
            continue
        v = voice_lag(out_env, ref_env, f)
        lag, voice = p[0], v[0] if v else 0.0
        if abs(lag - voice) > 1:
            lag = confirmed_lag(pic, out, f, lag, end, min_contrast)
        points.append({"t": round(f / FPS, 2), "picture": lag, "voice": voice,
                       "voice_corr": v[1] if v else None, "offset": round(lag - voice, 1)})
    return points, len(out) / FPS


def verdict(points, duration, min_points=8, tolerance=1.0, clip=False):
    """(passed, reasons). `duration` in seconds. `clip`: a motion test, where a face may not be on screen."""
    why = []
    if not clip:
        need = min(min_points, max(3, int(duration // 8)))
        if len(points) < need:
            why.append(f"only {len(points)} readable points (need {need})")
        for i, name in enumerate(("start", "middle", "end")):
            if not any(i * duration / 3 <= p["t"] < (i + 1) * duration / 3 for p in points):
                why.append(f"no readable point at the {name}")
        if not any(p["voice_corr"] for p in points):
            why.append("voice never matched the rough cut")
    bad = [p for p in points if abs(p["offset"]) > tolerance]
    if bad:
        why.append(f"{len(bad)}/{len(points)} points off by more than {tolerance:g} frame(s), worst {max(bad, key=lambda p: abs(p['offset']))['offset']:+g}")
    return not why, why


def check(video, ref, ranges=None, speed=1.0, report=None, clip=False, quiet=False, hold_from=None):
    """Measure, write the JSON report, print the table. Returns (passed, one summary line)."""
    for path in (video, ref):
        if not os.path.isfile(path):
            line = f"A/V sync FAIL: missing {path}"
            print(line)
            return False, line
    points, duration = measure(video, ref, ranges, speed, hold_from=hold_from)
    passed, why = verdict(points, duration, clip=clip)
    report = report or os.path.join("qa", f"av_sync_{os.path.splitext(os.path.basename(video))[0]}.json")
    os.makedirs(os.path.dirname(report) or ".", exist_ok=True)
    with open(report, "w", encoding="utf-8") as f:
        json.dump({"video": video, "ref": ref, "pass": passed, "reasons": why, "points": points}, f, indent=1)
    if not quiet:
        print("     t(s)  picture  voice  offset")
        for p in points:
            print(f"{p['t']:9.2f} {p['picture']:+8d} {p['voice']:+6.1f} {p['offset']:+7.1f}")
    line = (f"A/V sync {'PASS' if passed else 'FAIL'}: {os.path.basename(video)} · {len(points)} points · "
            f"{'; '.join(why) or ('all within ±1 frame' if points else 'no face on screen, not measured')} · {report}")
    print(line)
    return passed, line


def deliverables(project):
    """[(video, ranges or None, speed, hold_from or None)] for every composition in work/config/render_chain.json."""
    work = os.path.join(project, "work")
    with open(os.path.join(work, "config", "render_chain.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    outputs = list(cfg["outputs"].items())
    names = [o["name"] for _, o in outputs]
    twin = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "twin", "outputs.py")
    paths = subprocess.run([sys.executable, twin, work, "render", *names], check=True, capture_output=True,
                           text=True).stdout.split("\n")
    paths = [p for p in paths if p] or [os.path.join(work, cfg.get("out_dir", "../out"), n + ".mp4") for n in names]
    out = []
    for (comp, o), path in zip(outputs, paths):
        ranges = None
        if "trailer" in comp.lower():
            ranges = load_ranges(os.path.join(work, "remotion", "public", "data", "trailer_ranges.json"))
        out.append((path, ranges, float(o.get("speed", 1)), o.get("hold_from")))
    return out


def check_project(project):
    """Every deliverable of a project against its rough cut. Returns the failure lines (empty = pass)."""
    ref = os.path.join(project, "out", "roughcut_preview.mp4")
    try:
        todo = deliverables(project)
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as e:
        return [f"A/V sync FAIL: cannot list the deliverables ({e})"]
    bad = []
    for video, ranges, speed, hold_from in todo:
        report = os.path.join(project, "work", "qa", f"av_sync_{os.path.splitext(os.path.basename(video))[0]}.json")
        passed, line = check(video, ref, ranges, speed, report, quiet=True, hold_from=hold_from)
        if not passed:
            bad.append(line)
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video", nargs="?")
    ap.add_argument("--project", help="check every deliverable of this project folder")
    ap.add_argument("--ref", default="../out/roughcut_preview.mp4")
    ap.add_argument("--ranges", help="trailer: JSON list of rough-cut frame ranges [from, to], in output order")
    ap.add_argument("--range", help="a clip of rough-cut frames from:to (motion tests)")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--out", help="report path (default qa/av_sync_<video>.json)")
    a = ap.parse_args(argv)
    if a.project:
        return 1 if check_project(a.project) else 0
    if not a.video:
        ap.error("give a video or --project")
    ranges = load_ranges(a.ranges) if a.ranges else None
    if a.range:
        lo, hi = (int(x) for x in a.range.split(":"))
        ranges = [(lo, hi)]
    return 0 if check(a.video, a.ref, ranges, a.speed, a.out, clip=bool(a.range))[0] else 1


if __name__ == "__main__":
    sys.exit(main())
