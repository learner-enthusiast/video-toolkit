---
code: components/code/Stamp/Stamp.tsx
preview: components/code/Stamp/preview.png
props: "x, y, at, out, text, tone (orange|dim|alert), rotate, size, dark"
variants: "tone x3 · dark"
last_used: system-design-of-ai/data-01-vector-database-18
---
# Stamp

**Purpose:** a punchline badge that lands hard ("−62.5% load time", "Shipped").

**Props:** `text`, `tone`, `at`, `out`, `rotate` (default −6°).

**Look**
- A thick 4 px border in the tone color, uppercase Inter 800, letter-spacing 0.04em, on a translucent panel.
- Slightly rotated, placed over the related graphic but never over the face.

**Motion**
- Land: scale 1.6 → 1 with a stiff spring (low damping, small overshoot) plus a fade, over about 8 frames, with a stamp SFX at low volume.
- A single subtle shake (2 px, 4 frames) on impact. Never loop.
- Exit: fade over 8 frames.

**Gotchas**
- Use at most one stamp per beat, or it stops being a punchline.
- It triggers on the spoken number, not on the start of the sentence.

## Code

Saved: `components/code/Stamp/Stamp.tsx` (preview: `preview.png`). Import it, set props; extend with a new prop rather than copying. Brand values come from `components/code/theme.ts`.

- Code props: x, y, at, out, text, tone (orange|dim|alert), rotate, size, dark.
- Positioned by its centre (x, y).

`tone="alert"` uses the brand alert colour (Brand 2 failure punch stamps only; used by `nearest-drivers-hi`).

`dark` (added for Brand 4): on a punch scene (`punchBg` or `darkPanel`) the stamp is an `onPunch` (cream) outline and text with no fill, whatever the tone. Red on red disappears, so use it for every red-room punch.

**QA:** tagged `fillBox('stamp')`; pass `src` = the cue (`B07`) or Creative-take id (`CT3`) it comes from, else the layout QA flags it (`pipeline/fill-check.md`).
