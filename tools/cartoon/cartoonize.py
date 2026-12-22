#!/usr/bin/env python3
"""Cartoon a time range of a video with DCT-Net, on the NVIDIA card. Same frames, same audio.

usage: gpu-run dctnet-python tools/cartoon/cartoonize.py IN.mp4 OUT.mp4 --style anime [--from 4.8 --to 16.2]
         [--size 720] [--smooth 2.0] [--raw-align] [--report R.json]

Frames outside the range pass through (re-encoded, not styled). The input must be constant frame rate.
--from / --to: seconds on the video's timeline, --to exclusive; default the whole video.
--smooth: sigma, in frames, of the face-track smoothing. --raw-align: DCT-Net's own per-frame alignment (more jitter).
Exit 0 ok · 2 bad input · 3 no NVIDIA GPU · 4 output check failed (frame count, size, frame rate or audio).
"""
import argparse
import json
import os
import subprocess
import sys
import time

os.environ.setdefault("TF_FORCE_GPU_ALLOW_GROWTH", "true")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
SRC = os.environ.get("DCTNET_SRC", os.path.expanduser("~/.local/share/dctnet/DCT-Net"))
MODELS = os.environ.get("DCTNET_MODELS", os.path.expanduser("~/.cache/dctnet"))
STYLES = ["anime", "3d", "handdrawn", "sketch", "artstyle", "sd-design", "sd-illustration"]
BOX = 288


def die(code, msg):
    print(f"cartoonize: {msg}", file=sys.stderr)
    sys.exit(code)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=width,height,r_frame_rate,avg_frame_rate,nb_read_packets:stream_side_data=rotation",
                          "-of", "json", path], capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    rate = lambda r: (lambda a, b: int(a) / max(1, int(b)))(*r.split("/"))
    rot = next((abs(int(d["rotation"])) for d in s.get("side_data_list", []) if "rotation" in d), 0)
    w, h = (s["height"], s["width"]) if rot in (90, 270) else (s["width"], s["height"])
    return {"w": w, "h": h, "rate": s["r_frame_rate"], "fps": rate(s["r_frame_rate"]),
            "avg": rate(s["avg_frame_rate"]), "frames": int(s["nb_read_packets"])}


def audio_md5(path):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-map", "0:a:0?", "-c", "copy", "-f", "md5", "-"],
                       capture_output=True, text=True)
    return r.stdout.strip() or None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input"); ap.add_argument("output")
    ap.add_argument("--style", choices=STYLES, default="anime")
    ap.add_argument("--from", dest="start", type=float, default=0.0)
    ap.add_argument("--to", dest="end", type=float)
    ap.add_argument("--size", type=int, default=720, help="short side the model works at")
    ap.add_argument("--smooth", type=float, default=2.0)
    ap.add_argument("--raw-align", action="store_true")
    ap.add_argument("--report")
    a = ap.parse_args()
    real = os.path.realpath(a.output)
    if not os.path.isfile(a.input): die(2, f"no such file: {a.input}")
    if real == os.path.realpath(a.input) or "/raw/" in real or "/assets/" in real: die(2, "never writes over the input, raw/ or assets/")
    info = probe(a.input)
    if abs(info["fps"] - info["avg"]) > 0.01: die(2, "variable frame rate: conform it first (pipeline/probe-and-trim.md)")
    W, H, N = info["w"], info["h"], info["frames"]
    f0 = max(0, round(a.start * info["fps"])); f1 = N if a.end is None else min(N, round(a.end * info["fps"]))
    if f1 <= f0: die(2, "empty range")

    import cv2
    import numpy as np
    if not hasattr(np, "int"): np.int = int   # facelib was written for numpy < 1.24
    import tensorflow as tf
    gpus = tf.config.list_physical_devices("GPU")
    if not gpus: die(3, "TensorFlow sees no NVIDIA GPU; run it as `gpu-run dctnet-python ...` (never on the CPU)")
    gpu = tf.config.experimental.get_device_details(gpus[0]).get("device_name")
    sys.path.insert(0, SRC)
    tf1 = tf.compat.v1; tf1.disable_eager_execution()

    def net(name):
        g = tf1.Graph()
        with g.as_default():
            gd = tf1.GraphDef()
            with open(os.path.join(MODELS, a.style, name), "rb") as f: gd.ParseFromString(f.read())
            tf1.import_graph_def(gd, name="m")
        cfg = tf1.ConfigProto(allow_soft_placement=True); cfg.gpu_options.allow_growth = True
        s = tf1.Session(graph=g, config=cfg)
        return lambda x: s.run("m/output_image:0", {"m/input_image:0": x})
    bg, head = net("cartoon_bg.pb"), net("cartoon_h.pb")   # before facelib, whose sessions cap GPU memory
    import types
    import source.facelib.config as face_cfg   # facelib/LK imports this same file through the modelscope package: alias it
    for n in ("modelscope", "modelscope.models", "modelscope.models.cv", "modelscope.models.cv.cartoon",
              "modelscope.models.cv.cartoon.facelib"): sys.modules.setdefault(n, types.ModuleType(n))
    sys.modules["modelscope.models.cv.cartoon.facelib.config"] = face_cfg
    from source.facelib.facer import FaceAna
    from source.mtcnn_pytorch.src.align_trans import get_reference_facial_points, warp_and_crop_face
    import source.utils as utils
    facer = FaceAna(os.path.join(MODELS, "anime"))
    alpha = cv2.resize(cv2.imread(os.path.join(MODELS, a.style, "alpha.jpg"), 0), (BOX, BOX),
                       interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    k = min(1.0, a.size / min(W, H)); w, h = int(W * k), int(H * k)
    pw, ph = -(-w // 16) * 16, -(-h // 16) * 16

    def reader():
        p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-i", a.input, "-map", "0:v:0", "-fps_mode", "passthrough",
                              "-vf", "scale=in_color_matrix=bt709:out_range=pc", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"],
                             stdout=subprocess.PIPE, bufsize=W * H * 3)
        while True:
            b = p.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
        p.stdout.close(); p.wait()

    small = lambda f: cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
    t0 = time.time(); pts = np.full((f1 - f0, 5, 2), np.nan)
    for i, f in enumerate(reader()):   # pass 1: the face track
        if i >= f1: break
        if i < f0: continue
        s = small(f)
        try: boxes, marks, _ = facer.run(s[:, :, ::-1])
        except (IndexError, ValueError): facer.reset(); continue
        if not len(marks): facer.reset(); continue
        m = marks[0]   # the largest face
        pts[i - f0] = utils.get_f5p(m, s) if a.raw_align else [m[36:42].mean(0), m[42:48].mean(0), m[30], m[48], m[54]]
    found = ~np.isnan(pts[:, 0, 0]); missing = int((~found).sum())
    if found.any():
        x = np.arange(len(pts))
        for p in range(5):
            for c in range(2): pts[:, p, c] = np.interp(x, x[found], pts[found, p, c])
        if a.smooth > 0 and not a.raw_align:
            r = int(np.ceil(3 * a.smooth)); g = np.exp(-0.5 * (np.arange(-r, r + 1) / a.smooth) ** 2); g /= g.sum()
            pad = np.pad(pts, ((r, r), (0, 0), (0, 0)), "edge")
            pts = np.stack([np.tensordot(g, pad[j:j + 2 * r + 1], 1) for j in range(len(pts))])
    ref = get_reference_facial_points(default_square=True)

    def style(f, five):
        s = small(f); p = np.full((ph, pw, 3), 255, np.uint8); p[:h, :w] = s
        out = np.asarray(bg(p.astype(np.float32)))[:h, :w].astype(np.float32)
        if five is not None:
            crop, inv = warp_and_crop_face(s, five, ratio=0.75, reference_pts=ref, crop_size=(BOX, BOX), return_trans_inv=True)
            res = np.asarray(head(crop.astype(np.float32))).astype(np.float32)
            mask = cv2.warpAffine(alpha, inv, (w, h))[..., None]
            out = mask * cv2.warpAffine(res, inv, (w, h)) + (1 - mask) * out
        return cv2.resize(np.clip(out, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC)

    os.makedirs(os.path.dirname(real), exist_ok=True)
    tmp = real + ".part.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", info["rate"],
                            "-i", "-", "-i", a.input, "-map", "0:v", "-map", "1:a?", "-c:a", "copy",
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "h264_nvenc", "-preset", "p5",
                            "-rc", "vbr", "-cq", "17", "-b:v", "0", "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
    t1 = time.time(); smi = ""
    for i, f in enumerate(reader()):
        enc.stdin.write((style(f, pts[i - f0] if found.any() else None) if f0 <= i < f1 else f).tobytes())
        if i == f0:   # proof the work sits on the card, from the driver and not from TensorFlow
            smi = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader"],
                                 capture_output=True, text=True).stdout
    enc.stdin.close()
    if enc.wait(): die(4, "the encode failed")
    t2 = time.time()
    mine = [l for l in smi.splitlines() if l.split(",")[0].strip() == str(os.getpid())]
    o = probe(tmp); same = {"frames": o["frames"] == N, "size": (o["w"], o["h"]) == (W, H), "rate": o["rate"] == info["rate"],
                            "audio": audio_md5(tmp) == audio_md5(a.input)}
    rep = {"input": a.input, "output": a.output, "style": a.style, "range_frames": [f0, f1], "frames": [N, o["frames"]],
           "unchanged": same, "gpu": gpu, "nvidia_smi": mine[0] if mine else None, "frames_without_face": missing,
           "track_s": round(t1 - t0, 1), "style_s": round(t2 - t1, 1), "size": a.size, "smooth": 0 if a.raw_align else a.smooth}
    if a.report:
        with open(a.report, "w") as fh: json.dump(rep, fh, indent=1)
    print(json.dumps(rep))
    if not mine: die(3, "nvidia-smi does not list this process: not proven to be on the GPU")
    if not all(same.values()): die(4, f"output differs from the input: {same}; kept as {tmp}")
    os.replace(tmp, real)


if __name__ == "__main__":
    main()
