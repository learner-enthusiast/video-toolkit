---
code: components/code/LinkedSlider/LinkedSlider.tsx
preview: components/code/LinkedSlider/preview.png
props: "ends [left,right], knob [{at,value}], bars [{label,fn:'up'|'down',lo,hi,valueMax,unit,cost,warnAt}], tags [left,right], recap {text,at}, at, out, w"
variants: "slider + 2 linked bars + flipping tag · optional recap line under it"
status: draft
last_used: —
---
# LinkedSlider

**Purpose:** the "trade-off dial". One slider knob sweeps between two ends (small / big batch, exact / approximate) and linked bars grow or shrink with it, so the viewer sees one choice move two numbers. Seen in `motion-refs/cards/90471d7e.md` (Recall / Latency, tag "slower" <-> "faster", ~70 f per direction) and `3d3182b7.md` (knob sweeps on "small / big batch", a one-line recap fades in under it).

**Why not a DualMeter / TradeScale prop:** DualMeter is two vertical meters driven by counts, TradeScale is a balance; neither has a control. LinkedSlider composes `BudgetBar` (DualMeter export, used as a horizontal fill bar) and `lerp`; no code copied.

- **Look:** a card (brand surface, border, radius, shadow). Top: slider track with the two end labels under it and a round knob (accent fill, border). Over the knob a tag chip showing the side text. Below: one horizontal bar per `bars` entry with its label and a percent readout. Optional recap line under the card content.
- **Props:** `ends` [left, right] labels; `knob` keyframes `[{at, value 0..1}]`, eased (cubic ease-in-out) from one key to the next, held before the first and after the last; `bars` `[{label, fn, lo?, hi?, unit?}]`: `fn:'up'` fills as the knob goes right (lo -> hi), `'down'` shrinks (hi -> lo); `lo/hi` default 0.15 / 0.95 and are the bar fractions at the two ends; `tags` [text at left side, text at right side] (one chip, swaps at the knob midpoint with a shrink-and-pop); `recap {text, at}`; `at` entrance, `out` exit (fade 8 f), `w` card width (default 920).
- **Motion:** card springs in at `at`; the knob and bars move only from the keyframes (the caller sets each `at` on the spoken word); tag swaps with a short pop. Everything fades at `out`.
- **Rules:** bars move with the knob in the same frame (no lag, it is one cause); no red/green: the bar that gets "worse" stays the same accent, the label says which. One SFX per sweep (a soft slide) at the first key's `at`.
- **Units / cost (QA fix):** `valueMax` + `unit` print real values ("10,632 tok/s"); without them a dim "relative" caption shows. `cost: true` marks the bad bar: dim fill and label plus an accent warning mark past `warnAt` (default 0.7), never a colour change. Both bars may rise with the knob. The tag chip is `accent2` + `onAccent` text, clamped inside the card. Entrance: card pop, then track, tag, bars, labels staggered 5 f.
