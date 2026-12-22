#!/usr/bin/env python3
"""Mute test of a 9:16 reel's hook (pipeline/hook.md): is the first 5 s clear with the sound off?

usage (from work/): gpu-run vt-python tools/qa/mute_test.py <video> --config config/hook.json [--brand N] [--overlay] [--out qa/mute]
       vt-python tools/qa/mute_test.py --brand N    (token check only, no video)
Writes mute_5s.mp4 (no audio), still_<t>.jpg at 0.0 / 1.0 / 2.0 / 4.0 s, ocr.json and report.json.
--brand N also checks the hook tokens of components/code/themes/brandN.ts: hookText on hookSurface, and the accent
(hookHlText on hookHlBg when it is a block, else on hookSurface), each >= 3:1.
Exit 1: a check failed. A pass is a lead: vision-qa still judges the stills.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from tools.pipeline_config import load_config  # noqa: E402

W, H = 1080, 1920
TIMES = (0.0, 1.0, 2.0, 4.0)
CLIP_S = 5
WARN_WORDS, WARN_LINES = 14, 3   # no hard limit (pipeline/hook.md): above these, vision-qa judges the headline
MIN_CONTRAST = 3.0          # large text
# pipeline/hook.md, Safe zones (components/code/safeZone.ts; tests/test_hook.py checks they agree)
SAFE = {"x0": 65, "y0": 288, "x1": 1015, "y1": 1248, "railY": 1100, "railX1": 888, "notchY": 1152, "notchX1": 853}
THEME_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "components", "code", "themes")
OVERLAY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "icons", "ui", "overlays")
MAX_COVERED = 0.02          # share of a headline text box that may sit under platform UI
HEADLINE_BOTTOM = 700       # matching text below this belongs to the graphic, not the headline
TOLERANCE = 6               # px, OCR box padding
CAPTION_WINDOW = (1.0, 0.6)  # a caption on screen at t was spoken from t-1.0 to t+0.6


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def tokens(lines: list[str]) -> list[str]:
    return [t for t in (norm(w) for w in " ".join(lines).replace("**", "").split()) if t]


def block_problems(name: str, lines: list[str]) -> list[str]:
    return [] if tokens(lines) else [f"{name}: no words"]


def block_warnings(name: str, lines: list[str]) -> list[str]:
    out = []
    if len(lines) > WARN_LINES:
        out.append(f"{name}: {len(lines)} lines (over {WARN_LINES}: can it be read at one glance?)")
    words = len(tokens(lines))
    if words > WARN_WORDS:
        out.append(f"{name}: {words} words (over {WARN_WORDS}: can it be read at one glance?)")
    return out


def pixels(box: list[float]) -> tuple[float, float, float, float]:
    return box[0] * W, box[1] * H, box[2] * W, box[3] * H


def outside_safe(box: list[float]) -> bool:
    x0, y0, x1, y1 = pixels(box)
    if y1 > SAFE["notchY"] + TOLERANCE:
        right = SAFE["notchX1"]
    elif y1 > SAFE["railY"] + TOLERANCE:
        right = SAFE["railX1"]
    else:
        right = SAFE["x1"]
    return (x0 < SAFE["x0"] - TOLERANCE or y0 < SAFE["y0"] - TOLERANCE
            or x1 > right + TOLERANCE or y1 > SAFE["y1"] + TOLERANCE)


def spoken_phrases(words: list[tuple[float, str]], t: float) -> set[str]:
    """Every run of 1 to 3 words said around t, joined (OCR may glue a caption page together)."""
    near = [norm(w) for s, w in words if t - CAPTION_WINDOW[0] <= s <= t + CAPTION_WINDOW[1] and norm(w)]
    return {"".join(near[i:i + n]) for n in (1, 2, 3) for i in range(len(near) - n + 1)}


def evaluate(cfg: dict, ocr: dict[float, list], words: list[tuple[float, str]], contrast) -> list[dict]:
    """ocr: {t: [[text, score, [x0, y0, x1, y1] normalised]]}. contrast(t, box) -> ratio."""
    checks: list[dict] = []

    def add(name, problems):
        checks.append({"check": name, "pass": not problems, "problems": problems})

    swap = cfg.get("swap_lines") or []
    problems = block_problems("headline", cfg["lines"])
    if swap:
        problems += block_problems("swap", swap)
        if cfg.get("swap_s") is None or not 3.0 <= cfg["swap_s"] <= 4.0:
            problems.append(f"swap at {cfg.get('swap_s')} s (3.0 to 4.0)")
    need = max(4.0, cfg["swap_s"] + 1.2) if swap and cfg.get("swap_s") is not None else 4.0
    if cfg["end_s"] < need - 0.04:
        problems.append(f"hook ends at {cfg['end_s']} s, needs {need:.1f} s")
    add("word and timing limits", problems)
    warnings = block_warnings("headline", cfg["lines"]) + (block_warnings("swap", swap) if swap else [])
    if warnings:
        checks[-1]["warnings"] = warnings

    missing, unsafe, faint, captions, late_unsafe = [], [], [], [], []
    for t in sorted(ocr):
        items = ocr[t]
        swapped = bool(swap) and t >= cfg["swap_s"]
        lines = swap if swapped else cfg["lines"]
        wanted = "".join(tokens(lines))
        heading = [i for i in items if len(norm(i[0])) >= 2 and norm(i[0]) in wanted and pixels(i[2])[1] < HEADLINE_BOTTOM]
        phrases = spoken_phrases(words, t)
        if t < cfg["end_s"]:
            # the last 8 frames are the exit: the headline may be fading
            if t < cfg["end_s"] - 8 / 30:
                seen = "".join(norm(i[0]) for i in heading)
                gone = [w for w in tokens(lines) if w not in seen]
                if gone:
                    missing.append(f"{t:.1f}s: not read: {' '.join(gone)}")
                for text, _, box in heading:
                    if outside_safe(box):
                        unsafe.append(f"{t:.1f}s: {text!r} at {[round(v) for v in pixels(box)]}")
                    ratio = contrast(t, box)
                    if ratio < MIN_CONTRAST:
                        faint.append(f"{t:.1f}s: {text!r} contrast {ratio:.1f}:1")
            captions += [f"{t:.1f}s: {i[0]!r}" for i in items if i not in heading and norm(i[0]) in phrases]
        else:
            late_unsafe += [f"{t:.1f}s: {i[0]!r} at {[round(v) for v in pixels(i[2])]}"
                            for i in items if norm(i[0]) in phrases and outside_safe(i[2])]
    if 0.0 not in ocr:
        missing.append("no still at 0.0 s")
    add("headline readable from frame 0", missing)
    add("headline inside the safe zone", unsafe)
    add("headline contrast", faint)
    add("no captions during the hook", captions)
    add("captions after the hook inside the safe zone", late_unsafe)
    return checks


def covered_mask(overlay):
    """The pixels of a safe-zone overlay (RGBA, 1080x1920) that mark platform UI: its red zones.
    Above the rail zone the right side is ignored: both guides there are ad margins, not buttons (pipeline/hook.md)."""
    from PIL import ImageChops
    r, _, b, a = overlay.convert("RGBA").split()
    red = ImageChops.subtract(r, b).point(lambda v: 255 if v > 20 else 0)
    mask = ImageChops.multiply(red, a.point(lambda v: 255 if v >= 50 else 0))
    mask.paste(0, (SAFE["railX1"], SAFE["y0"], SAFE["x1"], SAFE["railY"]))
    return mask


def covered_share(mask, box: list[float]) -> float:
    crop = mask.crop(tuple(int(v) for v in pixels(box)))
    total = crop.width * crop.height
    return sum(crop.histogram()[128:]) / total if total else 0.0


def overlay_checks(cfg: dict, items: list, still: str, out: str, directory: str = OVERLAY_DIR) -> list[dict]:
    """Composite the 0.0 s still under every platform overlay and check the headline is clear of its UI."""
    from PIL import Image
    names = sorted(n for n in os.listdir(directory) if n.endswith(".png")) if os.path.isdir(directory) else []
    if not names:
        return [{"check": "platform overlays", "pass": False, "problems": [f"no overlay PNG in {directory}"]}]
    wanted = "".join(tokens(cfg["lines"]))
    heading = [i for i in items if len(norm(i[0])) >= 2 and norm(i[0]) in wanted and pixels(i[2])[1] < HEADLINE_BOTTOM]
    checks = []
    for name in names:
        stem = name[:-4]
        with Image.open(os.path.join(directory, name)) as o, Image.open(still) as s:
            overlay = o.convert("RGBA").resize((W, H))
            Image.alpha_composite(s.convert("RGBA").resize((W, H)), overlay).convert("RGB").save(
                os.path.join(out, f"still_0.0_{stem}.jpg"), quality=90)
        mask = covered_mask(overlay)
        problems = [] if heading else ["headline not read on the 0.0 s still"]
        problems += [f"{t!r}: {covered_share(mask, box):.0%} under platform UI"
                     for t, _, box in heading if covered_share(mask, box) > MAX_COVERED]
        checks.append({"check": f"headline clear of the UI overlay ({stem})", "pass": not problems, "problems": problems})
    return checks


def contrast_of(path: str, box: list[float]) -> float:
    """WCAG-style ratio between the light and dark ends of the pixels in a text box."""
    from PIL import Image
    with Image.open(path) as im:
        # OCR boxes are normalised to the input image, including half-size motion drafts.
        x0, y0, x1, y1 = box
        crop = im.convert("RGB").crop((int(x0 * im.width), int(y0 * im.height),
                                      int(x1 * im.width), int(y1 * im.height)))
        data = list(crop.getdata())

    def channel(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    lum = sorted(0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b) for r, g, b in data)
    low, high = lum[int(0.05 * (len(lum) - 1))], lum[int(0.95 * (len(lum) - 1))]
    return (high + 0.05) / (low + 0.05)


def hex_contrast(a: str, b: str) -> float:
    def lum(h):
        c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    lo, hi = sorted((lum(a), lum(b)))
    return (hi + 0.05) / (lo + 0.05)


def theme_tokens(brand: int, directory: str = THEME_DIR) -> dict[str, str]:
    path = os.path.join(directory, f"brand{brand}.ts")
    if not os.path.exists(path):
        sys.exit(f"--brand {brand}: no {path}")
    with open(path, encoding="utf-8") as f:
        return dict(re.findall(r"^\s*(\w+):\s*'([^']*)'", f.read(), re.M))


def token_checks(brand: int, directory: str = THEME_DIR) -> list[dict]:
    """The hook headline's colour pairs from the theme (large text: >= MIN_CONTRAST)."""
    t = theme_tokens(brand, directory)
    block = t.get("hookStyle") == "redroom" or t.get("captionHl") == "block"
    pairs = [("hookText", "hookSurface"), ("hookHlText", "hookHlBg" if block else "hookSurface")]
    checks = []
    for fg, bg in pairs:
        ratio = hex_contrast(t[fg], t[bg])
        checks.append({"check": f"brand {brand} token contrast {fg}/{bg}", "pass": ratio >= MIN_CONTRAST,
                       "problems": [] if ratio >= MIN_CONTRAST else [f"{t[fg]} on {t[bg]}: {ratio:.2f}:1 < {MIN_CONTRAST}:1"],
                       "ratio": round(ratio, 2)})
    return checks


def report(checks: list[dict]) -> bool:
    for c in checks:
        print(f"{'PASS' if c['pass'] else 'FAIL'}  {c['check']}" + (f"  ({c['ratio']}:1)" if "ratio" in c else ""))
        for problem in c["problems"]:
            print(f"      {problem}")
        for warning in c.get("warnings", []):
            print(f"      WARN {warning}")
    return all(c["pass"] for c in checks)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?", help="omit with --brand to check only the theme's hook tokens")
    ap.add_argument("--config", default="config/hook.json")
    ap.add_argument("--brand", type=int, help="label in the report; also checks the brand's hook token contrast")
    ap.add_argument("--out", default="qa/mute")
    ap.add_argument("--overlay", action="store_true", help="check the 0.0 s still under the platform UI overlays")
    args = ap.parse_args(argv)
    tokens_only = args.video is None
    if tokens_only and args.brand is None:
        ap.error("give a video, or --brand N for the token check alone")
    brand_checks = token_checks(args.brand) if args.brand is not None else []
    if tokens_only:
        passed = report(brand_checks)
        print(f"mute test (tokens, brand {args.brand}): {'PASS' if passed else 'FAIL'}")
        return 0 if passed else 1
    cfg = load_config(args.config, {"swap_lines": [], "swap_s": None, "timeline": "remotion/public/data/timeline.json"},
                      required=("lines", "end_s"))
    with open(cfg["timeline"], encoding="utf-8") as f:
        timeline = json.load(f)
    fps = timeline.get("fps", 30)
    words = [(w["s"] / fps, w["w"]) for w in timeline["words"] if w["w"]]
    os.makedirs(args.out, exist_ok=True)

    def ffmpeg(*cmd):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *cmd], check=True)

    ffmpeg("-i", args.video, "-t", str(CLIP_S), "-an", "-c:v", "copy", f"{args.out}/mute_5s.mp4")
    stills = {t: os.path.abspath(f"{args.out}/still_{t:.1f}.jpg") for t in TIMES}
    for t, path in stills.items():
        if os.path.exists(path):
            os.remove(path)
        ffmpeg("-ss", str(t), "-i", f"{args.out}/mute_5s.mp4", "-frames:v", "1", "-q:v", "2", path)
        if not os.path.exists(path):
            sys.exit(f"{args.video}: no frame at {t} s")
    with open(f"{args.out}/ocr_list.json", "w") as f:
        json.dump(list(stills.values()), f)
    ocr_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "video_inspect", "video_inspect_ocr.py")
    subprocess.run(["vt-ocr-python", ocr_script, f"{args.out}/ocr_list.json", f"{args.out}/ocr.json"], check=True)
    with open(f"{args.out}/ocr.json", encoding="utf-8") as f:
        raw = json.load(f)
    checks = evaluate(cfg, {t: raw.get(p, []) for t, p in stills.items()}, words,
                      lambda t, box: contrast_of(stills[t], box))
    if args.overlay:
        checks += overlay_checks(cfg, raw.get(stills[0.0], []), stills[0.0], args.out)
    checks += brand_checks
    passed = all(c["pass"] for c in checks)
    with open(f"{args.out}/report.json", "w", encoding="utf-8") as f:
        json.dump({"video": args.video, "brand": args.brand, "pass": passed, "checks": checks,
                   "stills": list(stills.values())}, f, indent=2)
    report(checks)
    print(f"mute test: {'PASS' if passed else 'FAIL'} -> {args.out}/report.json")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
