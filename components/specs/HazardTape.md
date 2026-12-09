---
code: components/code/HazardTape/HazardTape.tsx
props: "kind (line | frame), w, h, thick, at, dur, out, label, labelSide, angle"
variants: "line: a tape draws on under a diagram or as a limit line, with an optional label chip · frame: tape wraps a rect side by side (the safe card, the danger zone)"
last_used: —
---
# HazardTape

**Purpose:** a warning stripe that says "danger / limit / do not cross" without a word. Seen in `motion-refs/cards/1bce0b55.md` (a sweep under a diagram, a frame around the safe card, limit lines on bars).

- **Look:** diagonal stripes in `alert` and `inkFill`, with a 2 px `alert` edge. No other colours; it reads in every brand.
- **`kind: 'line'`:** a tape `w` px long and `thick` px tall (default 22) draws on from the left over `dur` frames (default 14, ease-in-out). `angle` tilts it (a diagonal sweep). `label` adds a chip at the end (`labelSide: 'end' | 'start'`), popping in when the tape lands: use it for a limit line ("LIMIT 24 GB").
- **`kind: 'frame'`:** the tape wraps a `w`×`h` rect clockwise from the top-left, one side after another, over `dur` frames (default 24). Place it around the card it guards; it never covers the card's content (it sits on the rect's edge, half outside).
- **Exit:** fades over 8 frames ending at `out`.
- **Rules:** one tape per idea; it is a hit, so it gets one SFX on landing (`pipeline/sound.md`). The stripes never crawl (no idle motion).
