---
code: components/code/BrowserWait/BrowserWait.tsx
preview: components/code/BrowserWait/preview.png
props: "at, request, full, replay, dimAt, out, title, requestLabel?, x?, y?"
variants: "default"
last_used: system-design-of-ai/13-voice-ai-latency
---
# BrowserWait

**Purpose:** A browser card that sends a request, spins while waiting, then loads the page.

**Use:** A request/response wait that a spinner hides; dims when the point moves on.

**Motion:** Card springs in; eased spinner; page rows grow in, 4 frames apart.

**Gotchas**

- Brand: no red/green; bad = dim grey + warning mark, good = accent (`brand.md`).
- All frames come in as data from spoken-word cues, never fixed times.

## Code

Saved: `components/code/BrowserWait/BrowserWait.tsx` (preview: `preview.png`). Import it, set props; extend with a new prop rather than copying. Brand values come from `components/code/theme.ts`.
- The title is `C.text` and the window dots are `C.textDim` rings, readable on the `tint` bar in every brand.
