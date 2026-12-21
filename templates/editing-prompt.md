# Build: <series / title> (<9:16 reel | long-form 16:9>)

> **Final video ≤ <2:59>. Pace ≥ 160 wpm (`tools/cut/pace.py`); speed-up never above <1.3x>.** <one line: script word count / expected pace, if useful>

**Project:** `projects/<name>/` (or `projects/<playlist>/<NN>-<topic>/`; create it with `/new-video` if missing).
**Brand:** <1 | 2 | 3 | 4> (brand.md)
**Hindi brand:** <1 | 2 | 3 | 4> (optional, for the Hindi twin; delete the line to use the same brand)
**Spine world:** <SystemCanvas | CodeMorph | DataStructureCanvas | SequenceWorld | ArticleWall | MapWorld> (`components/worlds.md`; delete the line to let the storyboard choose)
**Raw:** <where the talking head is; never modify `raw/`>.
**Carousel:** yes (optional; delete the line for no carousel)
**Music:** <id | music/tracks/<file> | none | audition [id1,id2,id3]> (delete the line for ★house rotation)
**Notes:** <series + episode, exceptions for this video, special assets/logos to reuse or download, caption spellings, number formatting, the 3 motion-test beats, components to build or extend, series-file updates>.
**GPU:** `gpu-run` (PRIME offload) for Whisper, renders and encodes; see `CLAUDE.md` → GPU.

Script CAPS = caption emphasis in both languages. Strip delivery marks `/` and `//` from captions.

Keep this layout (beat lines, the `S2  https://…` Sources block): then `tools/prep.py` runs Prep with no Claude session.

Everything else (quality bar, layout states, length rule and its step order, checkpoints, deliverables, logging) is fixed in `/reel` or `/coding-video`.

---

# Script

<paste the script: hook, business case / motifs, beats tagged `[B07 | mm:ss–mm:ss | HEAD|FULL|SPLIT]` (IDs `B01…`, unique, in order) with cues; a cue may cite a source as `[S2]`. Opener per `CLAUDE.md` → House numbers; delivery marks `POWER WORD`, `/`, `//` (`templates/script-reel.md`)>

`[00:00–00:04 | SPLIT | HOOK]`
HOOK TEXT: <the question or stakes: clear at one muted glance, fewest complete words> / <second line, with one **accent phrase**>
HOOK VISUAL: <the graphic that shows the problem>

`[B01 | 00:00–00:03 | SPLIT]` · "Click resend OTP three times / and the app says **too many** attempts. //" → <cue>
`[B02 | 00:03–00:05 | HEAD]` · "This is <Series>, number N." → SeriesTag (delete for a one-off)

## Sources

<the research behind the script, saved into `script.md` and captured in Prep (`pipeline/web-capture.md`). `use: proof | visual | context` (context = never captured) · `priority: must | nice` · `backup:` is optional. Claude searches only where it says `find the source`. Delete if the script has no sources.>
```
S2  https://…
    quote: "<exact text or number to find on the page>"
    beat: 3 · use: proof · priority: must
    backup: https://…
S3  find the source: <the fact>
    beat: 5 · use: proof · priority: nice
```

<optional acts: beats about one idea that share one world (`components/worlds.md`). One header line per act, then the beats; `CAMERA:` notes are optional. Delete if unused.>
`[B03–B05 | FULL | WORLD: SystemCanvas]`
`[B03 | 00:08–00:16 | FULL | WORLD: SystemCanvas]` · "<line>" → <what the viewer must understand> · CAMERA: user and API → the cache, on "<word>"
`[B04 | 00:16–00:24 | FULL | WORLD: SystemCanvas]` · "<line>" → <cue> · CAMERA: follow the request to the database
`[B05 | 00:24–00:30 | FULL | WORLD: SystemCanvas]` · "<line>" → <cue> · CAMERA: pull back to the whole system

## 60-second cut

<the spoken lines of the short cut, in order; this IS the trailer. Leave the section out for no trailer>

# Hindi script

<optional: the romanized Hindi script, one beat per line with the same IDs: `[B07 | SPLIT | tableScan="poori table"] <line>`. English Prep only saves it for the twin. Leave the section out if there is no twin.>

## Hindi 60-second cut

<optional: beat IDs, e.g. B01, B02, B05–B07, B18>
