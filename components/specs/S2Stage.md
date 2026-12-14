---
code: none yet (projects/tinder-geosharding/work/remotion/src/scenes/S2Stage.tsx)
props: "cue-keyed phases: globe, cells, cube, face, line, walk, bars, flow"
variants: "9:16 FULL / SPLIT (⇕)"
last_used: tinder-geosharding
---
# S2Stage

**Purpose:** how S2 sharding works, as one stage: lat-long grid → globe (polar cells vs equator, true areas) → load score per cell → cube with a Hilbert curve on a face → curve unrolls to one line of cells → walker adds load, cuts at the cap → cap sweep for the most even split → pin → coordinate → cell → shard.

SVG only, brand colours, slow orbit on 3D views. Curve and cut positions are computed, never hand-placed.
