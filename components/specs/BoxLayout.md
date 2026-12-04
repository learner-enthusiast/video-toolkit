---
code: components/code/layout/BoxProvider.tsx
props: "BoxProvider: state | layout [{at, state}], frames?, keepOut?, chrome?; useBox(); Stack, Compare, Flow {arrows}, Grid {minCol}, Slot {rect}; column(container, items, opts); fitHeadline(words, box, opts); measureBlock; fillBox(kind, id, {parent, hug, slot})"
---
# BoxLayout

**Purpose:** lay a scene out for the box it is in, so FULL fills the tall frame. **Never scale a square into FULL.** Rects come only from `components/code/worlds/_base/framing.ts` (worlds use the same file).

**Box** (`useBox()`): `{w, h, safe, aspect: 'tall' | 'square' | 'wide', state, textScale, keepOut}`. Scenes draw in box-local px. FULL 9:16 = 972x1240 (tall), SPLIT = 900x903 inside the card (square), long-form FULL = wide. With no `BoxProvider` it is the plain 972 px SPLIT card at scale 1, so older callers render as before.
- `box.fs(px)`: a card type size at this box's scale (tall FULL ×1.25, never under 28 px). Sizes follow the box; never zoom the scene.
- `box.rect(b => rect)`, `box.px(b => n)`: a per-box rect or number. During a switch they move from the old value to the new one on the layout spring (FLIP), so the switch is motion. A hard cut on a beat boundary is still allowed: use two `BoxProvider state=…` sequences.
- `keepOut`: the FULL caption band (frame y 1120–1248). `areas(box)` gives `main` above it and `foot` below it: put the payoff in `foot`.

**Primitives** (`layout/primitives.tsx`; each slot is a box of its own, so they nest and morph): `Stack` (column when tall, row otherwise) · `Compare` (two sides) · `Flow` (steps top→bottom when tall, left→right otherwise; `arrows[i]` cue draws arrow i and follows the layout) · `Grid` (columns from the box width) · `Slot` (one custom rect). Pure maths in `layout/box.ts` (tests: `tests/test_box_layout.py`).

**Compute first** (`layout/column.ts`, pure maths; tests `tests/test_column.py`)
- `column(container, items, {gap: 24, padBottom: 36, padTop, padX})` stacks top-down with one shared left/right edge. An item with `h` takes it; the rest share what is left by `grow`; `w` = shrink-wrapped and centred. It throws when they don't fit.
- `fitHeadline(words, box, {measure, …})` tries every 1–3 line split, keeps the balanced ones (longest / shortest line ≤ 1.35) and takes the largest font that fits the width and 32% of `box.h` (112 → 52 px; throws below). `prefer` (the author's breaks) wins within 10% of that size; `keep` stays on one line.
- Widths come from `layout/measure.ts` (`@remotion/layout-utils`, in every scaffolded project; an older project must install it at its Remotion version before using `HookHeadline`).
- A stack of scene cards gets its rects from `column`, `Stack` or `Grid`; mark each with `fillBox('chrome', id)` so the geometry lint reads it (`pipeline/fill-check.md`).

**Marking:** a component that reads the box is `⇕` in `components/index.md`. A `⇕` component hard-codes no card size (970–975): the lint fails it. When to migrate: `components/README.md`.

**Gotchas**
- A square layout centred in a tall box is still empty: change the arrangement (rows → columns, add the payoff in `foot`), not only the size.
- Rows that become columns cross: move in two legs through opposite corners, so the groups are always apart in x or y (`FlowDiagram/lanes.ts`), and test it.
- Time a switch so no cue lands inside its ~14 frames.
