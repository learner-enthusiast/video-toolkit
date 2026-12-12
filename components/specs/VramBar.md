---
code: components/code/VramBar/VramBar.tsx
props: "w, h, vertical, cap, segments {id, gb, label, at, tone}, bounce {at, label, w}, slabs {at, wasteAt, label}, pagesAt, extraAt"
variants: "vertical fill with OUT OF MEMORY bounce · horizontal reserved slabs morphing into packed pages"
last_used: system-design-of-ai/17-self-hosting-llms
---
# VramBar

**Purpose:** one GPU's memory as a bar, to scale (`cap` GB). Made to be hosted as a SystemCanvas node's `content`.

- `segments`: blocks that fill the bar in order; each slides in at its cue frame with its label and size.
- `bounce`: one more block hits the full bar, falls back grey, and the warning label lands. `w` (px, default 200) narrows the block when the shot is tight.
- `slabs` → `pagesAt`: each chat holds one big reserved slab, mostly hatched; at `pagesAt` the used parts break into small equal pages packed from the left, and `extraAt` frames add new chats into the freed space.
