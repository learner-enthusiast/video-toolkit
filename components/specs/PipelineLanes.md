---
code: components/code/PipelineLanes/PipelineLanes.tsx
preview: components/code/PipelineLanes/preview.png
props: "vis, bars, axis, zero?, zeroLabel?, guide?, marker?, bracket?, example?, exampleLabel?, dark?"
variants: "default · dark"
last_used: system-design-of-ai/13-voice-ai-latency
---
# PipelineLanes

**Purpose:** Stages as keyed bars on a time axis: end to end, then overlapped, with a total readout.

**Use:** Sequential vs overlapped latency, or two ranges compared on one axis (with `guide`). 960x500.

**Motion:** Bars ease between spans; the axis re-scales over 20 frames; the bracket can count down.

**Gotchas**

- Brand: no red/green; bad = dim grey + warning mark, good = accent (`brand.md`).
- All frames come in as data from spoken-word cues, never fixed times.
- `dark` (added for Brand 4): on a punch scene or as the red-room hook visual (`HookStack` passes `{dark}`): a `darkPanel` card with no border or shadow, cream bars and labels, wine text on the bars. The bracket keeps its normal colours, so leave it out of a dark lane chart until it gets a dark mode.

## Code

Saved: `components/code/PipelineLanes/PipelineLanes.tsx` (preview: `preview.png`). Import it, set props; extend with a new prop rather than copying. Brand values come from `components/code/theme.ts`.
