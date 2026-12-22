#!/usr/bin/env python3
"""Flicker of a styled video against its source: what changes between frames beyond real motion.

usage: dctnet-python tools/cartoon/flicker.py SOURCE.mp4 STYLED.mp4 [STYLED2.mp4 ...]   (CPU only)
Each frame is warped onto the next with the SOURCE's optical flow; the leftover difference (0-255 grey levels) is
flicker. `source` is the floor (noise and flow error). x_source = styled / source. Pixels the flow cannot explain are left out.
"""
import subprocess, sys
import cv2, numpy as np
W, H = 360, 640
def load(p):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", p, "-vf", f"scale={W}:{H}:flags=area", "-pix_fmt", "gray",
                          "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)
src = load(sys.argv[1]); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
maps = []
for a, b in zip(src, src[1:]):
    f = dis.calc(b, a, None); m = (gx + f[..., 0], gy + f[..., 1])
    e = cv2.absdiff(cv2.remap(a, *m, cv2.INTER_LINEAR), b); maps.append((m, e < 12))
def score(v):
    d = [cv2.absdiff(cv2.remap(a, *m, cv2.INTER_LINEAR), b)[ok].mean() for a, b, (m, ok) in zip(v, v[1:], maps)]
    return float(np.mean(d)), float(np.percentile(d, 95))
base = score(src); print(f"{'source':24} mean {base[0]:.2f}  p95 {base[1]:.2f}")
for p in sys.argv[2:]:
    v = load(p)
    if len(v) != len(src): print(f"{p}: {len(v)} frames, source has {len(src)}"); continue
    s = score(v); print(f"{p.split('/')[-1]:24} mean {s[0]:.2f}  p95 {s[1]:.2f}  x_source {s[0] / base[0]:.1f}")
