"""Point a twin's timeline at its plate (pipeline/hindi-twin.md, The plate).

The plate main.mp4 is already cut, held and sped, but the linked English code seeks it by srcIn at rate k.
So each segment's source range becomes its output range, less the code's picture lead, and k becomes 1.
Run after build_timeline.py; idempotent.

usage: vt-python tools/twin/plate_timeline.py projects/<name>-hi
"""
import json
import os
import sys


LEAD = 1  # HeadVideo.tsx PICTURE_LEAD: it offsets a lag seen only at k != 1; at k=1 the picture ran 1 frame early


def to_plate(timeline):
    """The timeline with every segment showing the plate frame of its own output frame."""
    segments = [{**s, "srcIn": s["from"] - LEAD, "srcOut": s["to"] - LEAD} for s in timeline["segments"]]
    return {**timeline, "k": 1, "segments": segments}


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or not os.path.basename(os.path.normpath(os.path.abspath(args[0]))).endswith("-hi"):
        print("usage: plate_timeline.py projects/<name>-hi", file=sys.stderr)
        return 2
    path = os.path.join(args[0], "work", "remotion", "public", "data", "timeline.json")
    with open(path, encoding="utf-8") as f:
        timeline = json.load(f)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_plate(timeline), f, ensure_ascii=False)
    print(f"plate timeline: {len(timeline['segments'])} segments, k 1 -> {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
