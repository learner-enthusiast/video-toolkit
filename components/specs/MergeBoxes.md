---
code: components/code/MergeBoxes/MergeBoxes.tsx
preview: components/code/MergeBoxes/preview.png
props: "MergeBoxes: at, split, title, left {icon,label}, right {icon,label}. SplitSlots: one, three, gone, question"
variants: "default"
last_used: system-design-of-ai/13-voice-ai-latency
---
# MergeBoxes

**Purpose:** One box splits into three slots, or three boxes merge into one and split back.

**Use:** "One thing is really three", or three stages fused into one model. 960x200.

**Motion:** Spring slide; dashed slots leave as their real nodes arrive.

**Gotchas**

- Brand: no red/green; bad = dim grey + warning mark, good = accent (`brand.md`).
- All frames come in as data from spoken-word cues, never fixed times.

## Code

Saved: `components/code/MergeBoxes/MergeBoxes.tsx` (preview: `preview.png`). Import it, set props; extend with a new prop rather than copying. Brand values come from `components/code/theme.ts`.
