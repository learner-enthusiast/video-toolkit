# Tutorial: <title>

**Message:** <one sentence the viewer could repeat>

**Brand:** 1 <1 | 2 | 3 | 4, `brand.md`>

**Audience:** <who> · **Outcome:** viewer can <do X> · **Target:** <n> min (word cap: `CLAUDE.md` → House numbers) · **Aspect:** 16:9 if > 3:00 (long-form); 9:16 only if ≤ 2:59 (reel)

Spoken lines use the teleprompter marks (`**power word**`, `/`, `//`; table and example in `templates/script-reel.md`).

## Glossary (exact spellings for captions)
- <term>, <term>

## Hook, then series tag
**On-screen text (from frame 0; long-form ≤ 6 words; 9:16: `pipeline/hook.md`):** <bold claim or result>
`[B01 | 00:00–00:03 | HEAD]` · "<hook: one direct question or promise, with a **power word**>? //" → <cue>
`[B02 | 00:03–00:05 | HEAD]` · "This is <Series>, number N." → SeriesTag `<Series> · #N` (series episodes only: delete for a one-off)

## Intro
`[B03 | mm:ss–mm:ss | HEAD]` · "<what we'll build and why it matters>" → LowerThird on my name

## Steps
Beats: `[Bnn | mm:ss–mm:ss | HEAD, FULL or SPLIT]` · spoken text → visual cue (trigger word in quotes). IDs are `B01…`, unique and in order across the whole script; a Hindi twin and the scene cues use them. The state tag is the layout plan (`brand.md` Layout); Claude may improve it (`CLAUDE.md`, Creative direction).

`[B04 | mm:ss–mm:ss | SPLIT]` · "<explain step 1, one idea / with one **power word**>. //" → screen `assets/<file>`, zoom to <region> on "<word>", Highlight <region>
`[B05 | mm:ss–mm:ss | FULL]` · "<explain step 2>" → FlowDiagram `A → B → C`, nodes on their words
`[B06 | mm:ss–mm:ss | HEAD]` · "<common mistake>" → BarCompare / Tag (bad → good)

## Recap
`[B07 | mm:ss–mm:ss | SPLIT]` · "<three takeaways>" → three Tags, one per phrase

## Close (`CLAUDE.md` → House numbers)
`[B08 | mm:ss–mm:ss | HEAD]` · "<one-line recap: the payoff of the hook>" → warm, captions only
`[B09 | mm:ss–mm:ss | HEAD]` · "Bye bye, sayonara!" with a wave
**End card** (5 s) → EndCard with links from `brand.md`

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
