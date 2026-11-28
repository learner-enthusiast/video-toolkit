# Reel: <title>

**Message:** <one sentence the viewer could repeat>

**Brand:** 1 <1 | 2 | 3, `brand.md`>

**Spine world:** <SystemCanvas | CodeMorph | DataStructureCanvas | SequenceWorld | ArticleWall | MapWorld, `components/worlds.md`; delete to let the storyboard choose>

**Platform:** Instagram / LinkedIn / Shorts · **Target:** final length, word cap, opener and close per `CLAUDE.md` → House numbers · **Aspect:** 9:16

## Glossary (exact spellings for captions)
- <term>, <term>

## Hook, then opener
**On-screen text (2–5 words, from frame 0):** <bold claim or result>
`[B01 | 00:00–00:03 | HEAD]` · "<hook line: boldest claim or result>" → <cue>
`[B02 | 00:03–00:05 | HEAD]` · "Namoshkar!" (timing and delivery: `CLAUDE.md` → House numbers)

## Beats
Beats: `[Bnn | mm:ss–mm:ss | HEAD, FULL or SPLIT]` · spoken text → visual cue (trigger word in quotes). IDs are `B01…`, unique and in order across the whole script; a Hindi twin and the scene cues use them. The cue says what the viewer must understand; the state tag is the layout plan (`brand.md` Layout). Claude may improve either (`CLAUDE.md`, Creative direction).

`[B03 | 00:05–00:11 | SPLIT]` · "<line>" → <what the viewer must understand>, on "<word>": <what appears>
`[B04 | 00:11–00:18 | FULL]` · "<line>" → <cue>
`[B05 | 00:18–00:23 | HEAD]` · "<line>" → <cue>

**Acts (optional, `pipeline/motion.md`).** Beats about one idea share one world (`components/worlds.md`) and the camera moves between them. Write an act header, tag each of its beats with the same `WORLD:`, and add `CAMERA:` notes where you care. Example:
`[Bnn–Bmm | FULL | WORLD: SystemCanvas]`
`[Bnn | mm:ss–mm:ss | FULL | WORLD: SystemCanvas]` · "<line>" → <cue> · CAMERA: user and API → the cache, on "<word>"
`[Bmm | mm:ss–mm:ss | FULL | WORLD: SystemCanvas]` · "<line>" → <cue> · CAMERA: pull back to the whole system

## Close (last 3–5 s; `CLAUDE.md` → House numbers)
`[B06 | mm:ss–mm:ss | HEAD]` · "<one-line recap: the payoff of the hook>" → <cue>
`[B07 | mm:ss–mm:ss | HEAD]` · "Bye bye, sayonara!" with a wave
**End card** (≤ 2 s, optional) → EndCard

## Assets (mine)
- `assets/<file>`: <what it shows>

## Web captures (Claude takes these with Playwright)
| # | URL (or "find the source") | Capture (element / full page / clip) | For beat | Focus on |
|---|---|---|---|---|
| 01 | <https://…> | <element: the pricing table> | <B2> | <the "per 1M tokens" row> |
