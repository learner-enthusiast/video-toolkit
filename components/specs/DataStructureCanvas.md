---
code: components/code/worlds/DataStructureCanvas/DataStructureCanvas.tsx
props: "data (DsData), code, stepLabel, shots, layout, frames, overview, hud"
preview: components/code/worlds/DataStructureCanvas/preview.png
preview_hnsw: components/code/worlds/DataStructureCanvas/preview-hnsw.png
variants: "array, linked list, tree, graph, hash map, stack, queue (array in motion; the rest on a still), layers (HNSW planes, draft: motion checked on stills), structure move (carry-over), graph node shapes + morph (git graph)"
last_used: git-storage
---
# DataStructureCanvas

**Purpose:** DSA as a world: the structure and the code line move together. Needs `--code`. Base: `components/specs/WorldBase.md`. Model: `components/code/worlds/DataStructureCanvas/model.ts`.

## Data
- **Structures** `{id, kind, x, y, title?, items, edges?, buckets?, indices?}`; kinds `array`, `linkedlist`, `tree` (items with `parent` + `side`), `graph` (items with `x`, `y`; `edges`), `hashmap` (items with `bucket`, `key`), `stack`, `queue`, `layers`. An item's `at` / `out` is its push/pop or insert/delete.
- **Steps** `{at, ops, note?, count?}`; ops: `pointer {name, to | null}` (slides; two on one slot stack), `compare {ids}` (small lift, accent2 ring), `swap {ids}` (both step out of line, travel, step back: they never touch; a swap past other boxes steps a whole box out), `mark {ids, mark}` with `active`, `visited`, `found`, `dim`, `none`.
- `note` is a short readout under the structure ("2 + 23 = 25  > 22"). `count: false` for a move that isn't a new step; the **step counter** shows the rest.
- **`code`** = `CodePane` props plus `x`, `y`; its `current: [{ref, at}]` keys move the line bar on the same cue frames as the steps.

## Layers (HNSW planes, draft)
From motion-refs 90471d7e. `{kind: 'layers', layerLabels: ['Layer 2', 'Layer 1', 'Layer 0'], layerAt?: [..], layerOut?, items, edges}`: stacked, skewed planes (SVG polygons, no three.js), top plane = layer 0 of the array = sparsest. Items carry `layer` and `x`, `y` **inside the plane** (0..`LAYER_W` 760, 0..`LAYER_H` 300). Positions are clamped in code to 25-75% of the depth and 48 px from the side edges (`layerClamp`), so nodes never touch an outline. The same vector on several planes is one item per plane (ids like `E2`, `E1`) at the same x, y, so the drop between planes is vertical.
- **Build order** (all frame props): plane outline draws in at `layerAt[k]` (default 14 frames before its first node) and fills; each node drops onto its plane at its `at` (stagger 3 frames); an edge draws 4 to 18 frames after both ends exist. `layerOut` fades planes and labels; nodes leave with their own `out`.
- **Search path** op `{type: 'path', ids, dur?: 16, found?}` in a step: hops draw one after another (4 frames apart) in the focus colour (`accent2`), the node reached is `active`, the one before `visited`, the last `found` (layers: accent2 fill, on-colour text, accent halo) when `found`. Faint dashed vertical guides join each node to its copy on the next plane. Planes are stroked `textDim` over a 0.92 surface fill; labels 28 px in `text` at 75%; the title uses the theme headline style. Consecutive ids on different planes make a descent line. Ids must be real items; consecutive same-plane ids should share an edge.
- `pointer`, `mark` and `compare` work on layer nodes as on a graph. Node labels are 32 px: keep values to 1–2 characters.
- Preview: `Preview-DataStructureCanvasHnsw` (frame 150 = `preview-hnsw.png`).

## Shaped nodes and morph (git graph)
From motion-refs 84ae0847. In a **`graph`** structure an item may set `shape`: `circle` (a commit), `box` (a file card, its name label or a tree) or `cube` (a blob, with its name under it), plus `w`, `h` (box) and `rows` (box lines under the value; a row with `at` types in). A graph with no `shape`, `w` or `morph` draws as before. `tree` stays binary: it can't share a child or chain commits, so git objects use `graph`.
- Op `{type: 'morph', id, x?, y?, w?, h?, shape?, value?, rows?, dur?: 20}`: one node glides and changes (card → name label → tree box); its wires follow. Old words leave in the first 40%, new ones arrive in the last 40%.
- A graph edge may take `{off: [[from, to], …]}` as a third entry: the wire is hidden in those frames and draws again after (a name that leaves its blob, a tree framed without its children).
- Marks `warn` (alert ring) and `fail` (alert fill). A box row takes `hl: [{at, out?, from?, to?}]` (those characters turn accent; underlined on a filled box). A box item takes `icon` (a logo under `public/`, on a light tile).
- Two files with the same content: two edges to **one** blob item, then `mark` it `active`.
- **Wires pick the facing sides**, so keep a parent above its child through every morph, or the wire jumps to another side.
- A box row wider than its box throws: widen the box or shorten the row (30 px mono, 18 px a character). Never shrink the text: shorten hashes to 7 characters and trim rows.
- Keep shot zoom at 0.94 or more (rows then read at 28 px or more). In 9:16 FULL, frame the lowest node and its name above the caption band (`dy`, `maxZoom`).
- The camera box covers every look a node takes, so frame shots with literal rects (`focus: {x, y, w, h}`).
- Preview: `code/_preview/code/index.tsx` (its own entry: it needs `--code`), `Preview-DataStructureCanvasGitTree` (frame 290 = `preview-gittree.png`) and `Clip-DataStructureCanvasGitTree`; data in `gitTree.ts` beside it.

## Carry-over (a node or structure that stays between scenes)
The world never remounts and one `DsData` runs the whole act, so identity is the **structure id** (and item id inside it). Do not swap `data` between scenes: that cuts. Instead keep everything in one `DsData` and use:
- op `{type: 'move', id: <structure id>, to: {x, y}, dur?: 24}`: the structure glides (ease in-out) to the new top-left; its items keep identity and state, the camera box follows. Chain moves freely. Put the element to carry in its **own** structure (a one-node `graph`), and let the others leave with `out` and new ones arrive with `at`.
- Item ids are unique across the whole data (an id in two structures is not supported): a carried element cannot hop from structure A to B as one item; use `move` on its own structure instead.
- Preview: `Preview-DataStructureCanvasCarry`.

## Rules
- **SPLIT:** the code pane fades out (dense code goes FULL, `brand.md`) and shots frame the structures only. A beat that needs the code stays FULL.
- Every value, comparison and result on screen must be correct: walk the algorithm by hand against the steps.
- Pointers and `active` use the brand's focus colour (`accent2`), `found` the good colour. On trees and graphs a pointer sits in the first free spot (below, the outer side, the other side, above), 16 px clear of every node and wire (`placePointer`); tree edges run bottom to top, and the camera box keeps room for it at the sides.
- A structure that swaps gets a higher title (`titleRise`), so a lifted box never covers it; indices and pointers fade out during the swap.
- Run as clips: `array`, and `graph` with shaped nodes (+ morph, move). The other kinds, `tree` included, were checked on stills only: check their motion before using them.
