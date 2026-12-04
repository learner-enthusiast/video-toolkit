#!/usr/bin/env python3
"""Tile stills into labelled sheets, so vision-qa reads a few images instead of one per call.

  vt-python tools/qa/stills_sheet.py work/qa/beats/*.png --out work/qa/sheets

Cells keep each still's aspect and never upscale. Six 9:16 stills make one 1620x1920 sheet
(3 x 2); text stays judgeable. Prints the sheet paths: give those to vision-qa, and the
single stills only when a flag is ambiguous.
"""
import argparse
import os
import sys

import cv2
import numpy as np

CELL_W, CELL_H, LABEL_H, GAP = 540, 960, 36, 8
BG = 40


def cell(path: str) -> np.ndarray:
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        sys.exit(f"stills_sheet: cannot read {path}")
    h, w = img.shape[:2]
    k = min(CELL_W / w, CELL_H / h, 1.0)
    img = cv2.resize(img, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)
    out = np.full((CELL_H + LABEL_H, CELL_W, 3), BG, np.uint8)
    h, w = img.shape[:2]
    x = (CELL_W - w) // 2
    out[LABEL_H:LABEL_H + h, x:x + w] = img
    name = os.path.splitext(os.path.basename(path))[0][:44]
    cv2.putText(out, name, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    return out


def sheets(paths: list[str], out_dir: str, cols: int = 3, rows: int = 2) -> list[str]:
    os.makedirs(out_dir, exist_ok=True)
    written = []
    for n in range(0, len(paths), cols * rows):
        group = [cell(p) for p in paths[n:n + cols * rows]]
        used_rows = (len(group) + cols - 1) // cols
        used_cols = min(cols, len(group))
        sheet = np.full((used_rows * (CELL_H + LABEL_H + GAP) - GAP, used_cols * (CELL_W + GAP) - GAP, 3), 128, np.uint8)
        for i, c in enumerate(group):
            y, x = (i // cols) * (CELL_H + LABEL_H + GAP), (i % cols) * (CELL_W + GAP)
            sheet[y:y + c.shape[0], x:x + c.shape[1]] = c
        path = os.path.join(out_dir, f"sheet_{n // (cols * rows) + 1:02d}.jpg")
        cv2.imwrite(path, sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
        written.append(path)
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stills", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--rows", type=int, default=2)
    a = ap.parse_args()
    for path in sheets(a.stills, a.out, a.cols, a.rows):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
