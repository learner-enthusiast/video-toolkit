"""Geometry lint (pipeline/fill-check.md): are cards and headlines aligned? Pure maths on the rects that
components mark with fillBox() (layout/FillProbe.tsx, read by layout_boxes.mjs). No image, no model."""
from __future__ import annotations

import re

from tools.qa.mute_test import SAFE

W = 1080
EDGE_TOL = 2          # px between left and right margins, or between the edges of stacked siblings
MIN_BOTTOM = 24       # px of air kept under the last block in its container
SETTLED = 0.99        # chrome mid-fade is mid-motion: not judged
H = 1920
EXTRAS = ("badge", "stamp", "pill", "sticker")          # must name their own src (a cue or Creative-take id)
READABLE = ("text", "capture", "logo", "key", "payoff") + EXTRAS   # kept inside the readable zone
FRAMED = ("card", "chrome", "facecam")                   # only kept inside the frame
COVERABLE = ("text", "capture", "logo")                  # an extra must not sit on these
SRC_ID = re.compile(r"^(B\d{2,}|CT\d+|house:[\w-]+)$")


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


def _related(a: dict, b: dict) -> bool:
    """one box is inside the other in the DOM (a pill's own text): never an overlap"""
    return a["id"] in (b.get("anc") or []) or b["id"] in (a.get("anc") or [])


def judge_roles(boxes: list[dict], t: dict, ids: set[str] | None = None, captures: dict | None = None,
                moving: bool = False) -> list[str]:
    """bounds, extras on text, text size, captures and unlisted extras (pipeline/fill-check.md). `moving`: a
    transition's own frames, where bounds are not judged. Flags that clip text or a capture start with CLIP."""
    flags: list[str] = []
    zone = t.get("readable", {"y0": SAFE["y0"], "y1": 1440})
    min_px = t.get("min_text_px", 30)
    shown = [b for b in boxes if b["w"] > 0 and b["h"] > 0 and b["opacity"] >= 0.5]
    for b in shown:
        kind, name = b["kind"], f"{b['kind']} \"{b['id']}\""
        x1, y1 = b["x"] + b["w"], b["y"] + b["h"]
        if not moving and b["opacity"] >= SETTLED and not b.get("pan"):
            if kind in READABLE:
                lim = right_limit(y1) if y1 > SAFE["railY"] else SAFE["x1"]
                out = [f"x={b['x']}px" if b["x"] < SAFE["x0"] - EDGE_TOL else "",
                       f"right={x1}px > {lim}" if x1 > lim + EDGE_TOL else "",
                       f"y={b['y']}px" if b["y"] < zone["y0"] - EDGE_TOL else "",
                       f"bottom={y1}px > {zone['y1']}" if y1 > zone["y1"] + EDGE_TOL else ""]
                out = [o for o in out if o]
                if out:
                    clip = "CLIP " if (kind in ("text", "capture") and (b["x"] < 0 or x1 > W or b["y"] < 0 or y1 > H)) else ""
                    flags.append(f"{clip}{name} outside the safe area ({', '.join(out)})")
            elif kind in FRAMED and (b["x"] < -EDGE_TOL or b["y"] < -EDGE_TOL or x1 > W + EDGE_TOL or y1 > H + EDGE_TOL):
                flags.append(f"{name} cut by the frame edge ({b['x']},{b['y']} {b['w']}x{b['h']})")
        if b.get("font") and b["font"] < min_px:
            flags.append(f"{name} text {b['font']} px < {min_px}")
        if kind in EXTRAS:
            src = b.get("src")
            if not src:
                flags.append(f"{name} has no src (an extra must come from a cue or Creative take)")
            elif ids is not None and src not in ids and not src.startswith("house:"):
                flags.append(f"{name} src {src} is not a cue or Creative-take id")
            elif not SRC_ID.match(src):
                flags.append(f"{name} src {src} is not a cue (B07) or Creative-take (CT3) id")
            for o in shown:
                if o["kind"] in COVERABLE and not _related(b, o):
                    ox, oy = _overlap(b, o)
                    if ox > EDGE_TOL and oy > EDGE_TOL:
                        flags.append(f"{name} covers {o['kind']} \"{o['id']}\" by {ox}x{oy} px")
        file = b.get("file") or ""
        cap = ((captures or {}).get(file) or (captures or {}).get(file.rsplit("/", 1)[-1])) if kind == "capture" else None
        if cap:
            scale = b["w"] / cap["w"] if cap.get("w") else 0
            if scale > 1.02:
                flags.append(f"{name} shown at {scale:.2f}x its captured size ({cap['w']} px wide)")
            if cap.get("text_px") and scale and cap["text_px"] * scale < min_px:
                flags.append(f"{name} text ~{round(cap['text_px'] * scale)} px on screen < {min_px} (crop closer)")
            if cap.get("type") == "full_page" and not cap.get("full_page_ok"):
                flags.append(f"{name} is a full-page capture; the prompt's Web captures row didn't ask for one")
    return flags


def split_band(boxes: list[dict], max_band: int) -> str | None:
    """the tallest empty band inside a SPLIT graphic, from the marked boxes (grid and pattern are never marked)"""
    panels = [b for b in boxes if b["kind"] in ("chrome", "card") and not b.get("parent") and b["opacity"] >= SETTLED]
    if not panels:
        return None
    panel = max(panels, key=lambda b: b["w"] * b["h"])
    top, bottom = panel["y"], panel["y"] + panel["h"]
    spans = sorted((max(b["y"], top), min(b["y"] + b["h"], bottom)) for b in boxes
                   if b is not panel and b["opacity"] >= 0.5 and b["w"] > 0 and b["h"] > 0
                   and panel["x"] <= b["x"] + b["w"] / 2 <= panel["x"] + panel["w"] and b["y"] < bottom and b["y"] + b["h"] > top)
    if not spans:
        return None
    gaps, at = [], top
    for a, z in spans:
        gaps.append((a - at, at, a))
        at = max(at, z)
    gaps.append((bottom - at, at, bottom))
    size, a, z = max(gaps)
    return f"empty band {size} px in the SPLIT graphic (y {a}–{z})" if size > max_band else None


def geometry_beats(cfg: dict) -> list[dict]:
    """[{id, comp?, frames}]: every FULL beat, every "geometry_beats" entry (SPLIT and hook beats) and frame 0
    of the clip that starts the video."""
    out = [{"id": c["name"] + " f0", "comp": c["comp"], "frames": [0]}
           for c in cfg.get("clips", []) if c.get("comp") and int(c["from"]) == 0]
    for b in [*cfg.get("full_beats", []), *cfg.get("geometry_beats", [])]:
        out.append({**b, "frames": b.get("frames")})
    return out


def check_geometry(beats: list[dict], frames_of, comp_of, boxes: dict, t: dict | None = None,
                   ids: set[str] | None = None, captures: dict | None = None) -> dict:
    """beats from geometry_beats(); boxes {"comp:frame": [...] | None}. A beat with no chrome measured is reported.
    With `t` (fill_check.json) every role is judged too (judge_roles, split_band)."""
    rows = []
    for b in beats:
        flags: dict[str, int] = {}
        marked = False
        moving = [range(int(a), int(z) + 1) for a, z in b.get("moving", [])]
        for f in frames_of(b):
            got = boxes.get(f"{comp_of(b)}:{f}") or []
            marked = marked or any(x["kind"] == "chrome" for x in got)
            found = judge_geometry(got)
            if t is not None:
                found += judge_roles(got, t, ids, captures, moving=any(f in r for r in moving))
                if b.get("state", "").upper() == "SPLIT" or b.get("split"):
                    band = split_band(got, t.get("max_empty_band_px", 300))
                    found += [band] if band else []
            for flag in found:
                flags.setdefault(flag, f)
        rows.append({"id": b["id"], "marked": marked, "flags": [f"{k} (f{v})" for k, v in flags.items()]})
    return {"flagged": [r["id"] for r in rows if r["flags"]], "beats": rows}
