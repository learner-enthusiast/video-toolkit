"""After Cut: the cut picture, the cut voice and the EDL (+ held frames) must all be the same length.

usage (from work/): vt-python tools/cut/check_cut.py [--video ../out/roughcut_preview.mp4]
Exit 1 on any mismatch: fix it before Compose."""
import argparse
import json
import os
import subprocess
import sys


def duration(path, stream):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", "stream=duration",
                          "-of", "csv=p=0", path], check=True, capture_output=True, text=True).stdout.strip()
    return float(out.split("\n")[0].strip(",")) if out else None


def check(work, video="../out/roughcut_preview.mp4"):
    """List of failures (empty = pass)."""
    path = lambda *p: os.path.join(work, *p)
    for need in ("edl.json", "holds.json", video):
        if not os.path.isfile(path(need)):
            return [f"missing {need} (tools/cut/render_cut.py writes holds.json)"]
    with open(path("edl.json"), encoding="utf-8") as f:
        edl = json.load(f)["segments"]
    with open(path("holds.json"), encoding="utf-8") as f:
        holds = json.load(f)
    frames = sum(round(b * 30) - round(a * 30) for a, b in edl) + sum(n for _, n in holds["holds_1x_frames"])
    one_x, sped = frames / 30, frames / 30 / holds["speed"]
    wanted = [("cut picture", video, "v:0", sped, 2), ("cut audio", video, "a:0", sped, 3),
              ("audio/voice.wav", "audio/voice.wav", "a:0", sped, 2),
              ("audio/voice1x.wav", "audio/voice1x.wav", "a:0", one_x, 1)]
    bad = []
    for name, file, stream, expect, tolerance in wanted:
        if not os.path.isfile(path(file)):
            if file != "audio/voice1x.wav":
                bad.append(f"missing {file}")
            continue
        got = duration(path(file), stream)
        if got is None or abs(got - expect) * 30 > tolerance:
            bad.append(f"{name} is {got} s, EDL + holds say {expect:.3f} s")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--video", default="../out/roughcut_preview.mp4")
    ap.add_argument("--work", default=".")
    a = ap.parse_args(argv)
    bad = check(a.work, a.video)
    print("cut check FAIL: " + "; ".join(bad) if bad else "cut check PASS: picture, voice and EDL match")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
