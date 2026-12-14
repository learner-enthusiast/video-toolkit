---
code: none yet (projects/tinder-geosharding/work/remotion/src/scenes/IndexBoard.tsx)
props: "keys [{at, mode}], w, h"
variants: "slab, scan, shrink, split, mesh, merge (=slab), tiles60, clock"
last_used: tinder-geosharding
---
# IndexBoard

**Purpose:** one search index as an object that can be scanned, shrunk, cut into shards and merged back. Fills a `SystemCanvas` node (`content`) or a card (⇕ by w/h).

360 tiles keep their ids, so every mode morphs from the one before (spring): `slab` one solid block with user dots · `scan` a sweep line plus scanned/useful meters · `shrink` smaller slab + straight size→time line · `split` six regional groups · `mesh` 360 tiny shards with fan-out wires and a straggler · `tiles60` 60 shards · `clock` 24 h dial with neighbouring shard load bars.

Numbers on it are spoken or marked illustrative.
