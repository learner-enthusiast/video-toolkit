---
code: components/code/LoopRing/LoopRing.tsx (needs the stick engine)
props: "stations [{label, sub, at, flip}], nodes [{id, label, deg, appear, lit, pulse}], dot [{at, deg, dur}], grow, solidAt, outerAt, centre {at, text}, flag {at, doneAt, text, doneText}, guest {at, stallAt, leaveAt, goneAt, labelAt, label}, hero, quiet. Fixed 1160x1100 box (RING): the caller scales it."
variants: "inner ring only · inner + unlit outer · lit nodes · stalled on a guest · hero lap"
last_used: system-design-of-ai/16-loop-engineering
---
# LoopRing

**Purpose:** a loop around a loop: the inner ring is what a system already repeats (an agent's steps); the outer ring is what is designed around it. One object that evolves across a video and doubles as its progress device.

## Shape
- **Inner ring:** 3–6 stations spaced evenly clockwise from the top; a glowing dot travels station to station; a centre label ("model + tools").
- **Outer ring:** a concentric circle with up to 5 nodes, placed between the inner stations' angles so labels don't collide.
- Box-aware: the ring takes `w`/`h`; radius = from the box. FULL (972x1240) shows both rings; a SPLIT card shows the same ring smaller, with node labels dropped under 30 px on screen (icons only).

## States
- **Node:** hidden → popped (accent-bright for ~15 frames) → unlit outline → lit (filled accent, glow). Lighting adds a ~30-frame ring flash.
- **Dot keys:** `{at, station}` moves the dot along the arc (ease-in-out), `laps` for fast laps, `stall {at, node}` leaves the inner ring and parks on an outer node.
- **Flag:** a "DONE?" flag at the top station; flips to "DONE ✓ (verified)".
- **Dim:** the inner ring greys and stops (waiting on a human).

## Look
- Theme tokens only: unlit = `border` stroke + `textDim` label; lit = `accent` fill with `onAccent` icon; the focused node gets `accent2` border and glow. No hard-coded colours.
- Labels in JetBrains Mono caps ≥ 30 px on screen.

## Motion
- Spring or ease-in-out only. Nodes stagger on their words; ring strokes draw on. The dot never teleports.

## Sound
`pop` per node appearing, `soft-pop` per inner station, one `tick` when a node lights.

## Gotchas
- Keep node positions identical in every state and layout, so the viewer reads it as the same object.
