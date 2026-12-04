---
code: components/code/CounterPair/CounterPair.tsx
preview: components/code/CounterPair/preview.png
props: "left {label, to, from?, at, dur?, countAt?}, right {label, value, at, showAt?, pending?}, w?, y?"
variants: "dark punch (default)"
last_used: Graphify
---
# CounterPair

**Purpose:** a two-number twist: one big number counts up (effort, reminders, attempts) beside a second that stays at a stark value (results, uses: 0). Dark punch style.

**Props:** `left` (label, count target, start, frame, duration), `right` (label, fixed value, frame), `w`, `y`.

**Look**
- Two dark tiles (#151515) side by side; small-caps Inter 800 labels; Inter 900 ~150 px numbers. The left number white, the right one orange with an orange border.

**Motion**
- Tiles enter with the brand rise; the left number counts with ease-out; the right number pops (scale 0.8 → 1) on its word.

## Box-aware (⇕)
Tall box: the two tiles stack, numbers 260 px (`BoxLayout.md`). Card: side by side as before. `w` / `y` apply to the card layout only.

## Code

Saved: `components/code/CounterPair/CounterPair.tsx` (preview: `preview.png`).
- A dark punch must not open on an empty card: bring both tiles in on the scene start (`left.at`, `right.showAt`), count on `left.countAt`, and show `pending` ("?") on the right until its word (`Graphify`).
- The numbers auto-fit the tile (sized once from the widest of `left.from`, `left.to` and a text/number `right.value`, so a count never changes size); 150 px / 260 px are caps.
