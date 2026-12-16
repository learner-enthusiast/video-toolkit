---
code: components/code/CubeField/CubeField.tsx
props: "count, seed, at, riseDur, commits [{at, x, label, highlightIndex}], fanDur, markIndex, markAt, markLabel, newBlobAt, newBlobLabel, out, w, h (override the box)"
variants: "rise only (no commits) · one commit fan · several commits fanning to the same field · marked cube + 'new blob' chip · highlighted line from a later commit to the marked cube"
last_used: git-storage
---
# CubeField

**Purpose:** the "huge number as a physical field" payoff: about 1000 wireframe cubes (files, blobs, rows) rise from a flat ellipse into a tilted plane; a commit above fans a thin line to every cube; one cube is marked and a new item pops beside it; a later commit fans to the same field with a single accent line to the new one ("reuse: only one thing is new"). Seen in `motion-refs/cards/84ae0847.md` (the 3D payoff, f2774 to f3135).

- **Not three.js (decision):** this is a **2.5D SVG projection** with manual perspective math (seeded, deterministic, no GL). Reasons: `@remotion/three` is not installed in the render project, 3D in Remotion needs a GL backend (swangle = CPU, forbidden by `pipeline/gpu.md`), and wireframe cubes are cheap as a few SVG paths. `Scene3DWorld` (remotion-bits) is CSS 3D for panels, not for 1000 edges.
- **Look:** cube edges in `textDim`, fan lines in `text` at low alpha, one accent (`accent`) for the marked cube, the "new blob" chip and the highlighted line. Commit nodes are `surface` circles with a `text` outline and a mono chip. Transparent background: sits on the page grid.
- **Box-aware (⇕):** reads `useBox()`. A tall (FULL) box gets a deeper field with its near rows just above the caption band, and the commits high; a square (SPLIT) box a wide shallow field. A FULL ↔ SPLIT switch blends the two. The 34 x 30 grid (at 1000) is the same in both, so no cube changes place. With `w`/`h` given, they override the box.
- **Rise:** over `riseDur` frames (default 30) cubes lift from a seeded disc (seen flat, so an ellipse) into the grid while the camera elevation tips from flat to tilted; each cube has its own seeded delay (spread, not linear).
- **Commits:** `commits[k] = {at, x, label?, highlightIndex?}`. `x` is the node's horizontal position as a fraction of the width: keep neighbours **at least 0.3 apart**, or their labels overlap. At `at` the node pops in and its lines draw down to every cube (nearest first, over `fanDur`, default 24). When the next commit lands, the earlier fan dims. `highlightIndex` (`'mark'` = the marked cube) draws one accent line once the fan has landed.
- **Mark:** `markAt` rings cube `markIndex` in accent (default: a cube left of centre, above the caption band). `newBlobAt` adds the `newBlobLabel` chip ("new blob"). The chip and `markLabel` sit above the field with a leader line down to the cube, never over the cubes.
- **Exit:** everything fades over 8 frames ending at `out`.
- **Rules:** `count` up to about 1500 (1000 renders 210 frames in under 20 s on the GTX 1650); cube order for `markIndex` is row-major, near row first. Set every `at` to its cue word. One SFX on the rise and on the highlighted line (`pipeline/sound.md`). Needs about 600 x 500 px minimum to read.

## Gotchas
- In FULL the whole field stays above the caption band (captions win over a low field), so it is a little narrower than the box and the strip under the band is empty.

- `path {at, to, nodes?, label?, stagger?, pulseAt?}`: accent nodes ("new tree") climb from the marked cube to commit `to`, one every `stagger` frames, then the line pulses. Put the commit's `at` after the last node, so it pops at the top of the path.
