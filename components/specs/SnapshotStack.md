---
code: components/code/SnapshotStack/SnapshotStack.tsx
props: "files [{name, lines}], at, tipAt, stackAt, count, countDur, copies, label, sizeChip {label, from, to, at, countAt, beside, dim}, panel {rows [{label, value, accent}], at}, out"
variants: "stack only · size chip that counts from one value to another · folder panel with one accent row"
last_used: git-storage
---
# SnapshotStack

**Purpose:** "every commit is a full snapshot" as an object: a wireframe tray holds 2–3 file cards, tips into perspective, and copies stack behind it into depth while the label counts `commit #1` → `commit #N`. Seen in `motion-refs/cards/84ae0847.md` (f152 to f323). The look is the brand's, not the card's.

- **Box-aware (⇕):** reads `useBox()`; no size props. FULL: the stack recedes up the tall box and the counter sits under the caption band (the payoff). SPLIT: the same inside the card. With no `BoxProvider` it draws 972x975 at the caller's position.
- **Order:** `at` the tray outline draws and the cards pop in (5 frames apart), with `label` + 1 · `tipAt` a spring tips the tray back (26°) and drops it to the front of the stack · `stackAt` copies slide back one by one over `countDur` (default 90) while the number runs to `count`.
- **In step:** `copies` (default 28) sample 1…`count`; the last copy lands on the frame the number reaches `count`. Far copies are smaller and fainter.
- **`sizeChip`:** a chip under the counter; at `at` its number runs `from` → `to` (strings such as `"1.3 MB"`: the leading number counts, the rest is kept). `dim` greys it.
- **`sizeChip.countAt` / `.beside`:** `countAt` = the frame the number starts to count (default `at`, when the chip pops); `beside` puts the chip on the counter's row, not under it (short boxes, e.g. a hook).
- **`panel`:** a folder panel that slides in over the far copies; an `accent` row fills with the accent once it has settled; the fill runs under the words, which turn on-accent when it lands.
- **Text:** at most 3 files. A file name or line that can't fit its card at 31 px (28 on screen after the tip) throws: shorten it (about 11 characters with 3 files, 18 with 2).
- **Rules:** set every `at` to its cue word; `tipAt` ≥ `at` + 30. SFX (`pipeline/sound.md`): one on the tip, one when the count lands.
