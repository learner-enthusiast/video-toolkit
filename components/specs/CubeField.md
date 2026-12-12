---
code: components/code/CubeField/CubeField.tsx
props: "w, h, count, seed, at, riseDur, commits [{at, x, label, highlightIndex}], fanDur, markIndex, markAt, markLabel, newBlobAt, newBlobLabel, out"
variants: "rise only (no commits) · one commit fan · several commits fanning to the same field · marked cube + 'new blob' chip · highlighted line from a later commit to the marked cube"
last_used: —
status: draft
---
# CubeField

**Purpose:** the "huge number as a physical field" payoff: about 1000 wireframe cubes (files, blobs, rows) rise from a flat ellipse into a tilted plane; a commit above fans a thin line to every cube; one cube is marked and a new item pops beside it; a later commit fans to the same field with a single accent line to the new one ("reuse: only one thing is new"). Seen in `motion-refs/cards/84ae0847.md` (the 3D payoff, f2774 to f3135).

- **Not three.js (decision):** this is a **2.5D SVG projection** with manual perspective math (seeded, deterministic, no GL). Reasons: `@remotion/three` is not installed in the render project, 3D in Remotion needs a GL backend (swangle = CPU, forbidden by `pipeline/gpu.md`), and wireframe cubes are cheap as a few SVG paths. `Scene3DWorld` (remotion-bits) is CSS 3D for panels, not for 1000 edges.
- **Look:** cube edges in `textDim`, fan lines in `text` at low alpha, one accent (`accent`) for the marked cube, the "new blob" chip and the highlighted line. Commit nodes are `surface` circles with a `text` outline and a mono chip. Transparent background: sits on the page grid.
- **Rise:** over `riseDur` frames (default 30) cubes lift from a seeded disc (seen flat, so an ellipse) into a `cols x rows` grid while the camera elevation tips from flat to tilted; each cube has its own seeded delay (spread, not linear).
- **Commits:** `commits[k] = {at, x, label?, highlightIndex?}`. `x` is the node's horizontal position as a fraction of `w` (0 to 1). At `at` the node pops in and its lines fan out to every cube (nearest first, over `fanDur`, default 14). When the next commit lands, the earlier fan dims. `highlightIndex` draws one accent line, after the fan, to that cube (use the marked cube).
- **Mark:** `markAt` rings cube `markIndex` in accent (default: a front-centre cube). `newBlobAt` pops the `newBlobLabel` chip ("new blob") beside it.
- **Exit:** everything fades over 8 frames ending at `out`.
- **Rules:** `count` up to about 1500; cube order for `markIndex` is row-major in the grid. Set every `at` to its cue word. One SFX on the rise and on the highlighted line (`pipeline/sound.md`). Needs about 600 x 500 px minimum to read.
