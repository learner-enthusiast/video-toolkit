---
code: components/code/worlds/ArticleWall/ArticleWall.tsx
props: "data (ArticleData), shots, layout, frames, overview, hud"
preview: "none: it would put other sites' pages in the repo"
variants: "quote pull-out"
last_used: world-kits-demo
---
# ArticleWall

**Purpose:** news and commentary as a world: real pages pinned on one wall, the camera flying between them. Takes ZoomPanFrame's idea (a camera over a still) to many stills on one canvas, and does the `Highlight` job with a marker. Base: `components/specs/WorldBase.md`. Captures: `pipeline/web-capture.md`.

## Prep
Sources captured in Prep (`work/captures/`, `pipeline/web-capture.md`) work as they are: `imgW`, `imgH`, `rects` from their `.boxes.json`. Don't capture them again. For a page that isn't a source:
`node tools/worlds/capture_article.mjs <manifest.json> <outDir>` with `{id, url, sentence}` per page: a mobile screenshot from just above the headline, the DOM box of **each line** of the sentence (`<id>.boxes.json`) and a check copy in `check/` (look at it). Copy the PNGs into `public/`. A bot wall ("Attention Required") is a stop, never a workaround: use another source or ask me.

## Data
- **Pages** `{id, src, imgW, imgH, x, y, w, cropH?, tilt?, source, date, logo?}`: `cropH` ends the page in a blank line below the marked sentence (never through a line of text). Source and date chip (`SourceChip`) on each.
- In SPLIT a shot on a mark frames the page's whole column around it (`<mark>:column`), so no line is cut at the sides.
- **Marks** `{id, page, rects, at, dur?}`: the marker (brand `accent2`) sweeps line by line, blended by the page's own colours so its letters stay on top; set `dark` on a page captured in dark mode.
- **Quotes** `{at, out, text, by}`: a pull-out over a dimmed wall. `text` is verbatim from the page.

## Rules
- Never alter, retype or reorder a page's content; only overlays are hidden. Headline and date stay in the capture.
- Pick a sentence near the headline when you can: a far one makes a very tall page that shrinks the whole overview.
- In a close-up the page's headline may leave the frame; open each page on its headline first.

**QA:** each page is tagged `fillBox('capture', …, {file})` for the layout QA (`pipeline/fill-check.md`): on-screen scale and text size are checked against `work/captures.json`.
