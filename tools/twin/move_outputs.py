#!/usr/bin/env python3
"""Move an older twin's deliverables into the English out/ under the -hindi names.

usage: vt-python tools/twin/move_outputs.py projects/<name>-hi            dry run: list, check clashes, change nothing
       vt-python tools/twin/move_outputs.py projects/<name>-hi --apply    move, and log it in both log.md files
Also lists the cover reshuffle when the brands differ, and moves the twin's rough cut preview into its work/.
Exit 1 = a name clash or no English main: nothing is moved.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from tools.twin import common  # noqa: E402

ROUGH_CUT = "roughcut_preview.mp4"


def plan(twin: str) -> dict:
    """{deliverables, covers, rough_cut: [(from, to)], left: [paths], missing: [names], clashes: [paths]}"""
    if not common.is_twin(twin):
        raise SystemExit(f"{twin} is not a twin (no twin_of)")
    english = common.english_of(twin)
    stem = common.english_stem(english)
    if not stem:
        raise SystemExit(f"no single delivered main video in {english}/out")
    out = os.path.join(twin, "out")
    deliverables, missing = [], []
    for kind, ending in common.KINDS.items():
        old, new = os.path.join(out, stem + common.SUFFIX + ending), common.hindi_out(english, kind)
        if os.path.isfile(old):
            deliverables.append((old, new))
        elif not os.path.isfile(new):
            missing.append(os.path.basename(old))
    rough = os.path.join(out, ROUGH_CUT)
    rough_cut = [(rough, os.path.join(twin, "work", ROUGH_CUT))] if os.path.isfile(rough) else []
    handled = {a for a, _ in deliverables + rough_cut}
    left = sorted(p for folder, _, files in os.walk(out) for p in (os.path.join(folder, n) for n in files) if p not in handled)
    covers = common.cover_moves(english) if common.brands_differ(twin) else []
    return {"deliverables": deliverables, "covers": covers, "rough_cut": rough_cut, "left": left, "missing": missing,
            "clashes": common.check_moves(deliverables + covers + rough_cut)}


def report(twin: str, p: dict) -> list[str]:
    base = os.path.dirname(os.path.normpath(twin)) or "."
    rel = lambda path: os.path.relpath(path, base)  # noqa: E731
    lines = [f"{twin}: brands {'differ' if common.brands_differ(twin) else 'match'}"]
    for title, moves in (("deliverables", p["deliverables"]), ("English covers", p["covers"]), ("rough cut (stays in the twin)", p["rough_cut"])):
        lines += [f"{title}:"] + ([f"  {rel(a)} -> {rel(b)}" for a, b in moves] or ["  nothing to move"])
        if title == "English covers" and moves:
            lines.append('  (and the "thumbnail" entry in the English *_social.json is repointed)')
    lines += [f"not found: {name}" for name in p["missing"]]
    lines += [f"left in place (not a deliverable): {rel(path)}" for path in p["left"]]
    lines += [f"CLASH, target exists: {rel(path)}" for path in p["clashes"]]
    return lines


def apply(twin: str, p: dict) -> None:
    english = common.english_of(twin)
    moves = p["deliverables"] + p["covers"] + p["rough_cut"]
    common.do_moves(moves)   # re-checks every target before the first rename
    common.record(twin, [os.path.basename(b) for _, b in p["deliverables"]])
    common.repoint_social(english, p["covers"])
    if moves:
        common.log_moves((english, twin), "Hindi twin outputs moved (tools/twin/move_outputs.py)", moves,
                         os.path.dirname(os.path.normpath(english)) or ".")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("twin")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    p = plan(args.twin)
    print("\n".join(report(args.twin, p)))
    if p["clashes"]:
        print("STOPPED: nothing was moved")
        return 1
    if args.apply:
        apply(args.twin, p)
        print("moved and logged in both log.md files")
    else:
        print("dry run: nothing changed (add --apply to move)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
