---
code: components/code/EvidenceCard/EvidenceCard.tsx
preview: "none: it would put other sites' pages in the repo"
props: "shot {src,imgW,imgH,rects,head?,dark?,keepText?,underline?}, source, date, logo, at, out, sweep [from,to], box, dim; sideMargin, chipSrc, fadeBottom, closeTop, shrinkAt"
variants: "with/without a separate headline strip"
last_used: claude-5.6
---
# EvidenceCard

**Purpose:** the **evidence flash**: a captured page shown for 1.5–3 s on a proof beat, as a card inside the current world (its `hud`), so the world stays up. News videos use `ArticleWall` instead.

**Motion:** the card springs in on its overview (headline to the quote) · zooms to the focus box, keeping the page's whole text column (made for the mobile capture; a wide desktop page zooms less) · the marker sweeps the quoted lines from `sweep[0]` to `sweep[1]` (the first and last word I say of the quote) · zooms back · exits over 8 frames.

## Data
From `work/captures/` (`pipeline/web-capture.md`): copy the PNGs into `public/`; `imgW`, `imgH`, `rects` come from `<id>….boxes.json`. If the manifest has a `head_file`, pass it as `shot.head` (`imgH` = that PNG's pixel height): the headline and date sit above the quoted block, with a torn edge between them. `source` and `date` are the manifest's `outlet` and `date`, checked against the page.

## Rules
- `out - at` is 45–90 frames. `sweep` needs 14 frames before it (the zoom) and 22 after it (zoom back and exit).
- Never alter, retype or reorder the page. `dark` for a page captured in dark mode. `underline` when the quoted text is printed in the accent's own hue (a fill would hide it).
- `box` is screen px, clear of my face and the captions.
- `closeTop` (image px, a gap between two text lines): the page holds one close framing from there, with no overview or zoom; size `box` to end in a gap too.
- `shrinkAt` (frame): the page shrinks into its own source chip over 12 frames and the chip stays until `out`, with no exit.

**QA:** each page is tagged `fillBox('capture', …, {file})` for the layout QA (`pipeline/fill-check.md`): on-screen scale and text size are checked against `work/captures.json`.
