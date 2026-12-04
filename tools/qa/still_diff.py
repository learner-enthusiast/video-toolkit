"""Before/after diff of component stills (a shared-component change must leave the other brands unchanged).

usage: vt-python -m tools.qa.still_diff <beforeDir> <afterDir> [--tol 8]
Compares every PNG in beforeDir with the same name in afterDir, in RGB. A pixel counts as changed when any
channel moves by more than --tol (default 8/255: GPU raster noise between two renders of the same code is
up to ~7). Exit 0: no still changed · 1: some changed or are missing · 2: bad arguments.
Never diff with PIL's getbbox on RGBA images: it reads only the alpha band, so opaque stills always look equal.
"""
import argparse
import os
import sys

import cv2
import numpy as np


def diff(a_path, b_path, tol=8):
    """{'changed': px over tol, 'noise': px changed but within tol, 'max': biggest channel delta, 'bbox': (x0, y0, x1, y1) | None}"""
    a, b = cv2.imread(a_path, cv2.IMREAD_COLOR), cv2.imread(b_path, cv2.IMREAD_COLOR)
    if a is None or b is None:
        raise ValueError(f"unreadable: {a_path if a is None else b_path}")
    if a.shape != b.shape:
        return {"changed": -1, "noise": 0, "max": 255, "bbox": None, "size": (a.shape[:2], b.shape[:2])}
    d = cv2.absdiff(a, b).max(axis=2)
    hit = d > tol
    ys, xs = np.nonzero(hit)
    bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else None
    return {"changed": int(hit.sum()), "noise": int(((d > 0) & ~hit).sum()), "max": int(d.max()), "bbox": bbox}


def compare(before, after, tol=8):
    """[(name, result | None when missing in after)] for every PNG in before, sorted"""
    out = []
    for n in sorted(os.listdir(before)):
        if not n.lower().endswith(".png"):
            continue
        b = os.path.join(after, n)
        out.append((n, diff(os.path.join(before, n), b, tol) if os.path.exists(b) else None))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--tol", type=int, default=8)
    a = ap.parse_args(argv)
    if not (os.path.isdir(a.before) and os.path.isdir(a.after)):
        print("still_diff: both arguments must be folders", file=sys.stderr)
        return 2
    rows = compare(a.before, a.after, a.tol)
    bad = [(n, r) for n, r in rows if r is None or r["changed"]]
    noisy = sum(1 for _, r in rows if r and not r["changed"] and r["noise"])
    print(f"{a.before} vs {a.after}: {len(bad)}/{len(rows)} stills changed (tol {a.tol}; {noisy} within noise)")
    for n, r in bad:
        if r is None:
            print(f"  {n}: missing in after")
        elif r["changed"] < 0:
            print(f"  {n}: size {r['size'][0]} vs {r['size'][1]}")
        else:
            print(f"  {n}: {r['changed']} px, max delta {r['max']}, bbox {r['bbox']}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
