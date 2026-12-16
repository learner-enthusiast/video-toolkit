---
code: components/code/SeriesTag/SeriesTag.tsx
preview: components/code/SeriesTag/preview.png
props: "series, episode, at, out, x, y, size"
variants: "one look; brands through theme tokens"
last_used: system-design-of-ai/data-01-vector-database-18
---
# SeriesTag

**Purpose:** the on-screen badge for the spoken series tag (`CLAUDE.md` → House numbers, Opener): `<Series> · #N`, e.g. "AI System Design · #7". One-offs have none. Not `PartBadge` (it marks parts of one topic and stays up).

**Look:** the library's outline pill (`TagPop`): theme surface, border and radius; the `#N` in the accent.

**Hook:** hidden while the hook headline is up; time `at`/`out` with `seriesTagWindow()` (`pipeline/hook.md`).

**Motion:** pops in on the tag's first spoken word and leaves just after its last one (cues, e.g. `B02.tagIn`, `B02.tagOut` with `"edge": "end"` plus about 8 frames).

**Place (9:16):** top-left at x 72, y 300, about 70 px tall, inside the safe zone (`pipeline/hook.md`) and above my face. While it shows, above-the-head captions sit at y ≥ 440, and in SPLIT a 320 × 90 px corner at the badge stays clear of card content.

**Data:** the series name and number come from `series/<playlist>.md` and the episode folder.
