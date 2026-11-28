---
code: components/code/vendor/remocn/whipPan.tsx
props: "direction, blur"
variants: "none"
last_used: nearest-drivers
---
# WhipPan

**Purpose:** a sideways whip between two peer scenes: both fly through the frame in one move with directional blur. For "meanwhile / next" jumps, not calm moments.

**Use:** `<Transit at={cue} dur={12} presentation={whipPan({direction: 'left'})} from={…} to={…} />`, or inside a `TransitionSeries`. 10–14 frames. SFX: whoosh.
