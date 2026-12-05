---
code: components/code/LockKeys/LockKeys.tsx
preview: components/code/LockKeys/preview.png
props: "w, h, at, scanAt, openAt, litAt, hit, label; KeyGlyph: size, color, cut, rotate"
variants: "placeholder, scanning, open; key (KeyGlyph export)"
last_used: system-design-of-ai/15-ai-math
---
# LockKeys

**Purpose:** A checker drawn as a padlock: hidden "?", scan sweep, shackle opens and glows on a pass; plus a re-cuttable key.

**Look:** brand card (`code/theme.ts`), tall box.

**Motion:** every timing is a frame prop fed from spoken-word cues; springs or ease-in-out only.

## Code

Saved: `components/code/LockKeys/LockKeys.tsx` (preview: `preview.png`). Import it, set props; extend with a new prop rather than copying.
