---
code: components/code/worlds/DataStructureCanvas/DataStructureCanvas.tsx
props: "data (DsData), code, stepLabel, shots, layout, frames, overview, hud"
preview: components/code/worlds/DataStructureCanvas/preview.png
variants: "array, linked list, tree, graph, hash map, stack, queue (array in motion; the rest on a still)"
last_used: world-kits-demo
---
# DataStructureCanvas

**Purpose:** DSA as a world: the structure and the code line move together. Needs `--code`. Base: `components/specs/WorldBase.md`. Model: `components/code/worlds/DataStructureCanvas/model.ts`.

## Data
- **Structures** `{id, kind, x, y, title?, items, edges?, buckets?, indices?}`; kinds `array`, `linkedlist`, `tree` (items with `parent` + `side`), `graph` (items with `x`, `y`; `edges`), `hashmap` (items with `bucket`, `key`), `stack`, `queue`. An item's `at` / `out` is its push/pop or insert/delete.
- **Steps** `{at, ops, note?, count?}`; ops: `pointer {name, to | null}` (slides; two on one slot stack), `compare {ids}` (small lift, accent2 ring), `swap {ids}` (both step out of line, travel, step back: they never touch; a swap past other boxes steps a whole box out), `mark {ids, mark}` with `active`, `visited`, `found`, `dim`, `none`.
- `note` is a short readout under the structure ("2 + 23 = 25  > 22"). `count: false` for a move that isn't a new step; the **step counter** shows the rest.
- **`code`** = `CodePane` props plus `x`, `y`; its `current: [{ref, at}]` keys move the line bar on the same cue frames as the steps.

## Rules
- **SPLIT:** the code pane fades out (dense code goes FULL, `brand.md`) and shots frame the structures only. A beat that needs the code stays FULL.
- Every value, comparison and result on screen must be correct: walk the algorithm by hand against the steps.
- Pointers and `active` use the brand's focus colour (`accent2`), `found` the good colour. On trees and graphs a pointer sits in the first free spot (below, the outer side, the other side, above), 16 px clear of every node and wire (`placePointer`); tree edges run bottom to top, and the camera box keeps room for it at the sides.
- A structure that swaps gets a higher title (`titleRise`), so a lifted box never covers it; indices and pointers fade out during the swap.
- Only `array` has run as a clip. The other kinds were checked on one still: check their motion before using them.
