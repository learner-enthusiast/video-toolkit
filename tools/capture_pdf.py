#!/usr/bin/env python3
"""Capture a quote from a PDF source: find it, render its paragraph, write the same boxes.json as a web capture.

capture_sources.mjs calls this when a source is a PDF (a .pdf URL, a download, or application/pdf). It needs
only poppler-utils (pdfinfo, pdftotext, pdftoppm). The page content is never changed.

usage: python3 -I tools/capture_pdf.py <file.pdf> --out-dir <captures> --stem <S1-name> [--quote "..."]
           [--also "..."]... [--url <source url>]
prints one JSON object: {status, reason, quote_found, page, file, head_file, boxes, title, date}
  status: ok | text-not-found (the quote is in no page) | error (not a readable PDF)
  quote_found: exact | prefix (only the first words matched: check the wording) | false | null (no quote)
writes <stem>.png (the quoted paragraph, 1200 px wide; with no quote, the top of page 1), <stem>.head.png
(page 1's first block: the title, when the quote is elsewhere) and <stem>.boxes.json (rects in image px).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

WIDTH_PX = 1200
PAD_PT = 10
PREFIX_WORDS = 6      # the same rule as capture_lib.mjs findQuote()


def norm(s: str) -> str:
    """Letters and digits only: hyphenated line breaks, ligature spacing and quote marks all drop out."""
    return re.sub(r"[^a-z0-9]", "", s.lower())


def info(pdf: Path) -> dict:
    out = subprocess.run(["pdfinfo", "-isodates", str(pdf)], capture_output=True, text=True)
    if out.returncode:
        raise ValueError(out.stderr.strip().splitlines()[-1] if out.stderr.strip() else "pdfinfo failed")
    fields = dict(line.split(":", 1) for line in out.stdout.splitlines() if ":" in line)
    fields = {k.strip(): v.strip() for k, v in fields.items()}
    date = fields.get("CreationDate") or fields.get("ModDate") or ""
    return {"pages": int(fields.get("Pages", "0") or 0), "title": fields.get("Title") or None,
            "date": date[:10] if re.match(r"\d{4}-\d{2}-\d{2}", date) else None}


def words_of(pdf: Path, page: int) -> list[tuple[str, tuple[int, int], list[float]]]:
    """(word, (block, line), [xMin, yMin, xMax, yMax] in pt) in reading order."""
    xml = subprocess.run(["pdftotext", "-bbox-layout", "-f", str(page), "-l", str(page), str(pdf), "-"],
                         check=True, capture_output=True, text=True).stdout
    root = ET.fromstring(re.sub(r'\sxmlns="[^"]+"', "", xml))
    out = []
    line_no = 0
    for bi, block in enumerate(root.iter("block")):
        for line in block.iter("line"):
            line_no += 1
            for w in line.iter("word"):
                out.append((w.text or "", (bi, line_no), [float(w.get(k)) for k in ("xMin", "yMin", "xMax", "yMax")]))
    return out


def find(words, quote: str) -> tuple[list[int], str] | None:
    """Indices of the words covering the quote: exact, else its first PREFIX_WORDS words."""
    text, owner = "", []
    for i, (w, _, _) in enumerate(words):
        n = norm(w)
        text += n
        owner += [i] * len(n)
    tries = [("exact", norm(quote))]
    head = " ".join(quote.split()[:PREFIX_WORDS])
    if len(quote.split()) > PREFIX_WORDS:
        tries.append(("prefix", norm(head)))
    for kind, want in tries:
        at = text.find(want) if want else -1
        if at >= 0:
            return list(range(owner[at], owner[at + len(want) - 1] + 1)), kind
    return None


def union(boxes):
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def render(pdf: Path, page: int, area, out: Path):
    """area in pt -> <out>.png, WIDTH_PX wide; returns (scale px/pt, x0 px, y0 px, w px, h px)."""
    dpi = max(36, round(WIDTH_PX / (area[2] - area[0]) * 72))
    s = dpi / 72
    x, y = round(area[0] * s), round(area[1] * s)
    w, h = round((area[2] - area[0]) * s), round((area[3] - area[1]) * s)
    subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", str(dpi), "-x", str(x), "-y", str(y),
                    "-W", str(w), "-H", str(h), "-png", "-singlefile", str(pdf), str(out)], check=True)
    return s, x, y, w, h


def pad(area):
    return [max(0, area[0] - PAD_PT), max(0, area[1] - PAD_PT), area[2] + PAD_PT, area[3] + PAD_PT]


def capture(pdf: Path, out_dir: Path, stem: str, quote: str | None, also: list[str], url: str | None) -> dict:
    try:
        meta = info(pdf)
    except ValueError as exc:
        return {"status": "error", "reason": f"not a readable PDF: {exc}", "quote_found": False if quote else None}
    pages = {p: words_of(pdf, p) for p in range(1, meta["pages"] + 1)}
    first = pages.get(1, [])
    title_block = [b for w, key, b in first if key[0] == first[0][1][0]] if first else []
    title = meta["title"] or (" ".join(w for w, key, _ in first if key[0] == first[0][1][0]) if first else None)
    result = {"status": "ok", "reason": None, "quote_found": None, "page": None, "file": None, "head_file": None,
              "boxes": None, "title": title, "date": meta["date"]}
    now = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    boxes = {"url": url, "title": title, "canonical": url, "capturedAt": now, "headline": None}

    if not quote:
        if not first:
            return {**result, "status": "error", "reason": "page 1 has no text"}
        area = pad(union([b for _, _, b in first]))
        area[3] = min(area[3], area[1] + (area[2] - area[0]) * 1.4)     # the top of the page, not all of it
        _, _, _, w, h = render(pdf, 1, area, out_dir / stem)
        (out_dir / f"{stem}.boxes.json").write_text(json.dumps({**boxes, "imgW": w, "imgH": h, "pdfPage": 1}, indent=2) + "\n")
        return {**result, "page": 1, "file": f"{stem}.png", "boxes": f"{stem}.boxes.json"}

    hit = None
    for p, words in pages.items():
        found = find(words, quote)
        if found and (hit is None or (hit[2] == "prefix" and found[1] == "exact")):
            hit = (p, found[0], found[1])
            if found[1] == "exact":
                break
    if not hit:
        return {**result, "status": "text-not-found", "reason": f"the quote is not in the PDF ({meta['pages']} pages)",
                "quote_found": False}
    page, idx, kind = hit
    words = pages[page]
    quote_words = [words[i] for i in idx]
    extra, notes = [], []
    for q in also:
        f = find(words, q)
        if f:
            extra.append((q, [words[i] for i in f[0]]))
        else:
            notes.append(f'also-quote not on page {page}: "{q}"')
    # the whole paragraph(s) around the quote and any also-quotes
    used = {key[0] for _, key, _ in quote_words} | {key[0] for _, ws in extra for _, key, _ in ws}
    area = pad(union([b for _, key, b in words if key[0] in used]))
    s, ox, oy, w, h = render(pdf, page, area, out_dir / stem)

    def px(b):
        return [round(b[0] * s - ox), round(b[1] * s - oy), round((b[2] - b[0]) * s), round((b[3] - b[1]) * s)]

    def line_rects(ws):
        lines: dict = {}
        for _, key, b in ws:
            lines.setdefault(key, []).append(b)
        return [px(union(v)) for v in lines.values()]

    boxes.update(imgW=w, imgH=h, rects=line_rects(quote_words), quote=px(union([b for _, _, b in quote_words])),
                 sentence=" ".join(wd for wd, _, _ in quote_words), pdfPage=page)
    if extra:
        boxes["extra"] = [{"sentence": q, "rects": line_rects(ws), "quote": px(union([b for _, _, b in ws]))} for q, ws in extra]
    (out_dir / f"{stem}.boxes.json").write_text(json.dumps(boxes, indent=2) + "\n")
    result.update(page=page, quote_found=kind, file=f"{stem}.png", boxes=f"{stem}.boxes.json")
    if kind == "prefix":
        notes.insert(0, "only the first words of the quote matched: check the wording")
    if title_block and not (page == 1 and first[0][1][0] in used):
        render(pdf, 1, pad(union(title_block)), out_dir / f"{stem}.head")
        result["head_file"] = f"{stem}.head.png"
    result["reason"] = "; ".join(notes) or None
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--stem", required=True)
    ap.add_argument("--quote")
    ap.add_argument("--also", action="append", default=[])
    ap.add_argument("--url")
    args = ap.parse_args(argv)
    try:
        result = capture(Path(args.pdf), Path(args.out_dir), args.stem, args.quote, args.also, args.url)
    except (subprocess.CalledProcessError, ET.ParseError, FileNotFoundError) as exc:
        result = {"status": "error", "reason": f"PDF capture failed: {str(exc).splitlines()[0]}",
                  "quote_found": False if args.quote else None}
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
