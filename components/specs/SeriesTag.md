---
code: components/code/SeriesTag/SeriesTag.tsx
preview: components/code/SeriesTag/preview.png
props: "series, episode, at, out, x, y, size"
variants: "one look; brands through theme tokens"
last_used: —
---
# SeriesTag

**Purpose:** the on-screen badge for the spoken series tag (`CLAUDE.md` → House numbers, Opener): `<Series> · #N`, e.g. "AI System Design · #7". One-offs have none. Not `PartBadge` (it marks parts of one topic and stays up).

**Look:** the library's outline pill (`TagPop`): theme surface, border and radius; the `#N` in the accent.

**Motion:** pops in on the tag's first spoken word and leaves just after its last one (cues, e.g. `B02.tagIn`, `B02.tagOut` with `"edge": "end"` plus about 8 frames).

**Place (9:16):** top-left at x 54, y 120, about 70 px tall. That is above the caption zones in every state (the highest is HEAD above-the-head, from y ≈ 350), above my face (out of the top ~12%) and inside the 5% margin. In SPLIT it overlaps the card's top-left corner: keep a 320 × 90 px corner clear while it shows.

**Data:** the series name and number come from `series/<playlist>.md` and the episode folder.
