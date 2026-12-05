---
code: components/code/RoughPaper/RoughPaper.tsx
preview: components/code/RoughPaper/preview.png
props: "w, h, title, lines [{text, at, y, x?, size?, strikeAt?, tone?}], children; Ink: d, at, dur, accent, width"
variants: "ruled sheet, struck lines, ink strokes"
last_used: system-design-of-ai/15-ai-math
---
# RoughPaper

**Purpose:** A ruled sheet where a model's or person's working is inked line by line, with strikes and hand-drawn marks.

**Look:** brand card (`code/theme.ts`), tall box.

**Motion:** every timing is a frame prop fed from spoken-word cues; springs or ease-in-out only.

## Code

Saved: `components/code/RoughPaper/RoughPaper.tsx` (preview: `preview.png`). Import it, set props; extend with a new prop rather than copying.
