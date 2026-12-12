---
code: components/code/Hatch/Hatch.tsx
props: "Hatch: w, h, at, dur, out, dir (right | left | down), dashed, tone (alert | dim), label · HatchBar: w, h, fill, fillAt, wasteAt, reserveAt, out, fillLabel, wasteLabel, reserve (dashed) · WaveGrid: rows, cols, cell, gap, at, stagger, dur, out, tone (accent | accent2 | alert), from (tl | br)"
variants: "Hatch: diagonal alert stripes sweep across a rect (wasted space, idle state), or a dashed alert outline (a reservation) · HatchBar: one bar = filled part + hatched remainder, optional dashed reservation drawn first · WaveGrid: rows x cols cells fill in a diagonal wave (GPU cores, user grid)"
last_used: —
status: draft
---
# Hatch

**Purpose:** hatched waste as one vocabulary across a video (`motion-refs/cards/3d3182b7.md`): "GPU busy" bar = tiny fill + hatched rest; KV reservation = dashed outline, small fill, rest hatched "wasted 1900 tokens". Plus the diagonal-wave grid fill (a GPU's core grid next to a CPU's 4 cores). One file, three exports.

**Look (matches the existing vocabulary):** VramBar's `slabs` and PipelineLanes-style waste use 45 degree stripes (`repeating-linear-gradient(45deg, dim 0 6px, transparent 6px 16px)`) and a 3 px outline (dashed for a reservation, 3 px, textDim). `Hatch` keeps that geometry (6 px stripe, 10 px gap, 45 deg, 3 px outline) but in `textDim` on a `surface` base (waste is dim, never accent): `tone: 'alert'` (default) is stronger (0.65) and shows the warning chip (`accent2` background, `onAccent` text, spring pop in about 4 f); `tone: 'dim'` is quieter (0.5), no chip (identical to VramBar, for quiet waste inside a VramBar scene). No code is shared: VramBar and CallTimeline keep their own inline gradients (they were not edited).

## `Hatch` (a rect, absolutely sized `w` x `h`)
- Stripes sweep in over `dur` frames (default 18, ease-in-out) from `dir` (`right` = grows left to right, `left`, `down`). Stripes stay fixed in the rect, they never crawl or slide.
- `dashed`: dashed alert outline only (a reservation), no stripes; the outline fades in over the same `dur`.
- `label`: a chip (alert background, `onAccent` text) pops in centered when the sweep lands.
- Exit: fades over 8 frames ending at `out`.

## `HatchBar` (fill + hatched waste in one bar)
- A `w` x `h` bar (`BORDER`, `R`). `fill` (0..1) is the used share: an accent segment grows from the left at `fillAt` (default 0). The remainder `1 - fill` is hatched, sweeping in at `wasteAt` (default `fillAt + 16`).
- `reserve`: before the fill, a dashed alert outline around the whole bar draws in at `reserveAt` (default `fillAt - 14`); it stays as the bar's edge.
- `fillLabel` sits inside the fill (if it fits), `wasteLabel` is the chip centered on the hatched part ("wasted 1900 tokens").
- Exit: fades over 8 frames ending at `out`.

## `WaveGrid` (diagonal wave fill)
- `rows` x `cols` cells of `cell` px (default 56) with `gap` (default 10). Each cell fills (12 f ease-in-out scale + colour) one `stagger` (default 4 f, rule 4-6) after the previous diagonal (`row + col`), so the wave crosses the grid corner to corner. Total `dur = 12 + stagger * (rows + cols - 2)` (52 f for 4 x 8); pass `dur` to override. `from: 'br'` starts at the bottom-right.
- `tone`: `accent` (default), `accent2` or `alert`. Unfilled cells show `fill` with a `border` outline.
- Exit: the cells fade over 8 frames ending at `out`.

**Rules:** one hatch idea per scene; the hatch landing is a hit (one SFX, `pipeline/sound.md`); fills are triggered by the word timestamp of "waste / idle / empty". Never mix `tone` values inside one chart.
