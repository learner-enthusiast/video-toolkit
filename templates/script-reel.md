# Reel: <title>

**Message:** <one sentence the viewer could repeat>

**Brand:** 1 <1 | 2 | 3 | 4, `brand.md`>

**Spine world:** <SystemCanvas | CodeMorph | DataStructureCanvas | SequenceWorld | ArticleWall | MapWorld, `components/worlds.md`; delete to let the storyboard choose>

**Platform:** Instagram / LinkedIn / Shorts · **Target:** final length, word cap, opener and close per `CLAUDE.md` → House numbers · **Aspect:** 9:16

## Glossary (exact spellings for captions)
- <term>, <term>

## Teleprompter marks (`tools/script_marks.py`; how to write them: `/scriptwriting`, Delivery)
| Mark | Meaning | In the edit |
|---|---|---|
| `**word**` here / `WORD` in the teleprompter | power word | a caption accent-highlight word |
| `/` | short breath | normal pause tightening |
| `//` | beat before a reveal or punchline | the pause is held (`CLAUDE.md` → House numbers) |

Write `**word**` so the real casing stays ("**Earth**", "**H3**"); CAPS is also read, for pasted teleprompter text. A slash is a mark only after a word or on its own ("A/B" and links aren't). `vt-python tools/teleprompter.py projects/<name>` writes what I read. Three lines:
```
Click resend three times / and the app says **too many** attempts. //
That's not the app being **rude**. //
A tiny **counter** / is doing its job.
```

## Hook, then series tag
Hook cue (`pipeline/hook.md`; add `HOOK SWAP @3.8s: …` for the one swap). No `HOOK TEXT` line: Claude writes it for your OK.
`[00:00–00:04 | SPLIT | HOOK]`
HOOK TEXT: <the question or stakes: clear at one muted glance, fewest complete words> / <second line, with one **accent phrase**>
HOOK VISUAL: <the graphic that shows the problem>
`[B01 | 00:00–00:03 | HEAD]` · "<hook: one direct question or promise, with a **power word**>? //" → <cue>
`[B02 | 00:03–00:05 | HEAD]` · "This is <Series>, number N." → SeriesTag `<Series> · #N` (series episodes only: delete for a one-off)

## Beats
Beats: `[Bnn | mm:ss–mm:ss | HEAD, FULL or SPLIT]` · spoken text → visual cue (trigger word in quotes). IDs are `B01…`, unique and in order across the whole script; a Hindi twin and the scene cues use them. The cue says what the viewer must understand; the state tag is the layout plan (`brand.md` Layout). Claude may improve either (`CLAUDE.md`, Creative direction).

`[B03 | 00:05–00:11 | SPLIT]` · "<a short line with one **power word** / then a 2–3 word punch>" → <what the viewer must understand>, on "<word>": <what appears>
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

## Sources
<!-- what the script's facts rest on; Claude captures them (pipeline/web-capture.md). Cite them in cues as [S2].
     use: proof | visual | context (context = background, never captured) · priority: must | nice.
     Optional lines: backup: <second URL for the same fact> · backup-quote: "<its wording>". A fact with no URL: S3  find the source: <the fact>.
     Claude searches only for those. No sources: delete the section. -->
```
S2  <https://…>
    quote: "<exact text or number to find on the page>"
    beat: <3> · use: proof · priority: must
    backup: <https://…>
```
