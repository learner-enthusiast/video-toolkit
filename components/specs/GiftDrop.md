# GiftDrop

**Purpose:** the hook visual of "free" things with a catch: a model block drops into an open gift box, the price tag flips `$$$` → `$0 FREE` and swings, then the tag's string pulls taut to a dim `$` that ticks `$ → $$ → $$$` ("strings attached").

**Props:** `rect` (the visual's window), `end` (frame the hook leaves), `dropAt`, `flipAt`, `stringAt` (frames; defaults 8, 30, 75).

**Look:** brand colours only. Box: surface fill, 2 px border, brand radius, an accent lid ribbon. Block: ModelBlock "1.1T". Tag: PriceTag hanging from the box's right edge on a string. No emojis.

**Motion:** settled at frame 0 (box open, block hovering above it with the tag showing `$$$`; keyed before frame 0). Drop = spring with squash on landing; flip = split-flap 10 frames; swing = damped sine on the tag (rotate ≤ 14°, decays over ~40 frames); string draws with `draw()`; the dim `$` ticks every 14 frames. Exit with the hook (slide up/fade over 8 frames).

**Gotchas:** no spoken words on screen during the hook; labels short (`$$$`, `$0 FREE`, `$`).

**Added for amazon-ergo (2026-12-06).**
