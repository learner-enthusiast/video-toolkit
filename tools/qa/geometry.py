"""Geometry lint (pipeline/fill-check.md): are cards and headlines aligned? Pure maths on the rects that
components mark with fillBox() (layout/FillProbe.tsx, read by layout_boxes.mjs). No image, no model."""
from __future__ import annotations

from tools.qa.mute_test import SAFE

W = 1080
EDGE_TOL = 2          # px between left and right margins, or between the edges of stacked siblings
MIN_BOTTOM = 24       # px of air kept under the last block in its container
SETTLED = 0.99        # chrome mid-fade is mid-motion: not judged


def right_limit(y1: float) -> int:
    return SAFE["notchX1"] if y1 > SAFE["notchY"] else SAFE["railX1"] if y1 > SAFE["railY"] else SAFE["x1"]


def _rows(boxes: list[dict]) -> list[list[dict]]:
    """siblings that share vertical extent form one row (side by side); rows read top to bottom"""
    rows: list[list[dict]] = []
    end = None
    for b in sorted(boxes, key=lambda b: b["y"]):
        if rows and b["y"] < end - EDGE_TOL:
            rows[-1].append(b)
            end = max(end, b["y"] + b["h"])
        else:
            rows.append([b])
            end = b["y"] + b["h"]
    return rows


def _overlap(a: dict, b: dict) -> tuple[float, float]:
    return (min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]),
            min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"]))


def judge_geometry(boxes: list[dict]) -> list[str]:
    """flags for one frame's marked boxes. A chrome box's container is its `parent`, else the frame."""
    flags: list[str] = []
    chrome = {b["id"]: b for b in boxes if b["kind"] == "chrome" and b["opacity"] >= SETTLED and b["w"] > 0 and b["h"] > 0}
    groups: dict[str | None, list[dict]] = {}
    for b in chrome.values():
        parent = b.get("parent")
        groups.setdefault(parent if parent in chrome else None, []).append(b)
    for parent, kids in groups.items():
        box = chrome[parent] if parent else {"x": 0, "w": W}
        where = f"'{parent}'" if parent else "the frame"
        spans = []
        for row in _rows(kids):
            x0 = min(b["x"] for b in row)
            x1 = max(b["x"] + b["w"] for b in row)
            left, right = x0 - box["x"], box["x"] + box["w"] - x1
            names = "+".join(b["id"] for b in row)
            if abs(left - right) > EDGE_TOL:
                flags.append(f"off-centre: {names} in {where}: left {left} px, right {right} px")
            if not all(b.get("hug") for b in row):
                spans.append((names, x0, x1))
        for i, side in ((1, "left"), (2, "right")):
            if spans and max(s[i] for s in spans) - min(s[i] for s in spans) > EDGE_TOL:
                flags.append(f"{side} edges differ in {where}: " + ", ".join(f"{s[0]} {s[i]}" for s in spans))
        for n, a in enumerate(kids):
            if parent:
                gap = box["y"] + box["h"] - (a["y"] + a["h"])
                # a slot isn't drawn: filling it is fine, spilling out of it is not
                need = -EDGE_TOL if box.get("slot") else MIN_BOTTOM
                if gap < need:
                    flags.append(f"bottom gap: {a['id']} leaves {gap} px in {where} (min {max(need, 0)})")
            for b in kids[n + 1:]:
                ox, oy = _overlap(a, b)
                if ox > EDGE_TOL and oy > EDGE_TOL:
                    flags.append(f"overlap: {a['id']} and {b['id']} by {ox}x{oy} px")
    for b in boxes:
        if b["kind"] not in ("key", "payoff") or b["opacity"] < 0.5 or b["w"] <= 0:
            continue
        y1, x1 = b["y"] + b["h"], b["x"] + b["w"]
        if y1 > SAFE["railY"] and b["x"] < W and x1 > right_limit(y1) + EDGE_TOL:
            flags.append(f"in the right rail: {b['id']} right edge {x1} > {right_limit(y1)} (bottom y {y1})")
    return flags


def geometry_beats(cfg: dict) -> list[dict]:
    """[{id, comp?, frames}]: every FULL beat, every "geometry_beats" entry (SPLIT and hook beats) and frame 0
    of the clip that starts the video."""
    out = [{"id": c["name"] + " f0", "comp": c["comp"], "frames": [0]}
           for c in cfg.get("clips", []) if c.get("comp") and int(c["from"]) == 0]
    for b in [*cfg.get("full_beats", []), *cfg.get("geometry_beats", [])]:
        out.append({**b, "frames": b.get("frames")})
    return out


def check_geometry(beats: list[dict], frames_of, comp_of, boxes: dict) -> dict:
    """beats from geometry_beats(); boxes {"comp:frame": [...] | None}. A beat with no chrome measured is reported."""
    rows = []
    for b in beats:
        flags: dict[str, int] = {}
        marked = False
        for f in frames_of(b):
            got = boxes.get(f"{comp_of(b)}:{f}") or []
            marked = marked or any(x["kind"] == "chrome" for x in got)
            for flag in judge_geometry(got):
                flags.setdefault(flag, f)
        rows.append({"id": b["id"], "marked": marked, "flags": [f"{k} (f{v})" for k, v in flags.items()]})
    return {"flagged": [r["id"] for r in rows if r["flags"]], "beats": rows}
