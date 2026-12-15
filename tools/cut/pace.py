#!/usr/bin/env python3
"""Pace rule: every final is at least 160 wpm, never sped above the cap (1.3x), never slowed down.

  vt-python tools/cut/pace.py --script ../script.md --edl edl.json            # English
  vt-python tools/cut/pace.py --transcript transcript/hi/cut_roman.txt --cut-seconds 190.4   # Hindi
  vt-python tools/cut/pace.py --words 430 --cut-seconds 200 --limit none     # long-form
  vt-python tools/cut/pace.py --check out/roughcut_preview.mp4 --script ../script.md [--speed 1.3]

Prints one JSON line. Plan mode: wpm_1x, k_floor, k_length, k, final_seconds, wpm_final, fits, action
(`ok` | `cut_lines`), capped (the floor or the length needed more than the cap). Run `render_cut.py 1` first
(it writes holds.json beside the EDL), then this, then `render_cut.py <k>`.
Words = tokens with a letter or digit. wpm = spoken words / cut length at 1x, end card excluded, pauses included.
Check mode: wpm of a rendered video (a file named roughcut* has no end card; any other file has one at its end).
Exit 0 = ok, 2 = check failed or cut_lines needed, 1 = bad input.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

FPS = 30
WORD = re.compile(r"[^\W_]", re.U)


def ceil2(x: float) -> float:
    """Round UP to 0.01 (6-place round first, so 160/125 = 1.28 stays 1.28)."""
    return math.ceil(round(x * 100, 6)) / 100


TIMED_LINE = re.compile(r"^\s*\d+(?:\.\d+)?\s+\d+(?:\.\d+)?\s+(.*)$")


def count_lines(text: str) -> int:
    """Plain text; a `start end word` line (hindi_captions --romanize-only) counts only its word."""
    return sum(count_words((TIMED_LINE.match(line) or [None, line])[1]) for line in text.splitlines())


def count_words(text: str) -> int:
    return sum(1 for t in text.split() if WORD.search(t))


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def _json(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def script_words(path: str) -> int:
    """Spoken words of the main script (not a short-cut or Hindi section), marks removed."""
    from tools.script_marks import spoken_spans, strip_marks
    text = _read(path)
    return sum(count_words(strip_marks(text[s.start:s.end])) for s in spoken_spans(text) if s.first)


def transcript_words(path: str) -> int:
    """Whisper JSON (segments[].words, words, text), a word list or plain text."""
    raw = _read(path)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return count_lines(raw)
    items: list = []
    if isinstance(data, dict) and data.get("segments"):
        for seg in data["segments"]:
            items += seg["words"] if seg.get("words") else [seg.get("text", "")]
    elif isinstance(data, dict) and isinstance(data.get("words"), list):
        items = data["words"]
    elif isinstance(data, list):
        items = data
    elif isinstance(data, dict) and data.get("text"):
        items = [data["text"]]
    return sum(count_words(i if isinstance(i, str) else (i.get("word") or i.get("text") or "")) for i in items)


def edl_seconds(path: str) -> float:
    """1x cut length: EDL frames + the room-tone frames in holds.json beside it."""
    segs = _json(path)["segments"]
    frames = sum(round(b * FPS) - round(a * FPS) for a, b in segs)
    holds = os.path.join(os.path.dirname(os.path.abspath(path)), "holds.json")
    if os.path.isfile(holds):
        frames += sum(h[1] for h in _json(holds).get("holds_1x_frames") or [])  # [at, n] pairs
    return frames / FPS


def probe_seconds(path: str) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True)
    if out.returncode or not out.stdout.strip():
        sys.exit(f"pace.py: ffprobe could not read {path}")
    return float(out.stdout.strip())


def plan(words: int, cut_1x: float, end_card: float = 2.0, limit: float | None = 179.0,
         cap: float = 1.3, floor: float = 160.0) -> dict:
    wpm_1x = words / (cut_1x / 60)
    k_floor = ceil2(max(1.0, floor / wpm_1x))
    k_length = ceil2(cut_1x / (limit - end_card)) if limit else 1.0
    need = max(1.0, k_floor, k_length)
    k = min(cap, need)
    final = cut_1x / k + end_card
    fits = limit is None or final <= limit + 1e-9
    return {"words": words, "cut_1x_seconds": round(cut_1x, 2), "wpm_1x": round(wpm_1x, 1), "k_floor": k_floor,
            "k_length": k_length, "k": k, "capped": need > cap + 1e-9, "final_seconds": round(final, 2),
            "wpm_final": round(words / (cut_1x / k / 60), 1), "fits": fits, "action": "ok" if fits else "cut_lines"}


def check(video: str, words: int, end_card: float, limit: float | None, cap: float, floor: float,
          speed: float | None) -> dict:
    dur = probe_seconds(video)
    rough = os.path.basename(video).startswith("roughcut")
    speech = dur if rough else dur - end_card
    total = dur + end_card if rough else dur
    wpm = words / (speech / 60)
    held = speed is not None and speed >= cap - 0.005
    fits = limit is None or total <= limit + 1e-9
    ok_pace = wpm >= floor - 0.5 or held
    return {"video": os.path.basename(video), "words": words, "speech_seconds": round(speech, 2),
            "final_seconds": round(total, 2), "wpm_final": round(wpm, 1), "held_at_cap": held,
            "pace_ok": ok_pace, "fits": fits, "action": "ok" if ok_pace and fits else "cut_lines" if not fits else "fail_pace"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--words", type=int)
    ap.add_argument("--script")
    ap.add_argument("--transcript")
    ap.add_argument("--cut-seconds", type=float)
    ap.add_argument("--edl")
    ap.add_argument("--end-card", type=float, default=2.0)
    ap.add_argument("--limit", default="179", help="seconds, or `none` for long-form")
    ap.add_argument("--cap", type=float, default=1.3)
    ap.add_argument("--floor", type=float, default=160.0)
    ap.add_argument("--check", metavar="VIDEO")
    ap.add_argument("--speed", type=float, help="speed-up the video was cut at (check mode)")
    ap.add_argument("--holds", help="holds.json to read the speed from (check mode)")
    a = ap.parse_args(argv)
    limit = None if a.limit.lower() == "none" else float(a.limit)
    if a.words is not None:
        words = a.words
    elif a.script:
        words = script_words(a.script)
    elif a.transcript:
        words = transcript_words(a.transcript)
    else:
        sys.exit("pace.py: give --words, --script or --transcript")
    if words <= 0:
        sys.exit("pace.py: no spoken words found")
    if a.check:
        speed = a.speed
        if speed is None and a.holds and os.path.isfile(a.holds):
            speed = _json(a.holds).get("speed")
        res = check(a.check, words, a.end_card, limit, a.cap, a.floor, speed)
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res["action"] == "ok" else 2
    if a.cut_seconds is not None:
        cut = a.cut_seconds
    elif a.edl:
        cut = edl_seconds(a.edl)
    else:
        sys.exit("pace.py: give --cut-seconds or --edl")
    res = plan(words, cut, a.end_card, limit, a.cap, a.floor)
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["action"] == "ok" else 2


if __name__ == "__main__":
    sys.exit(main())
