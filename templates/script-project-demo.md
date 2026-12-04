# Project demo: <project name>

**Message:** <one sentence the viewer could repeat>

**Brand:** 1 <1 | 2 | 3 | 4, `brand.md`>

**URL:** <sub.domain> · **Target:** <n> min (word cap: `CLAUDE.md` → House numbers) · **Aspect:** 16:9 + 9:16 trailer if > 3:00 (long-form); 9:16 only if ≤ 2:59 (reel)

Spoken lines use the teleprompter marks (`**power word**`, `/`, `//`; table and example in `templates/script-reel.md`).

## Glossary (exact spellings for captions)
- <term>, <term>

## Opening (hook, series tag, pitch)
**On-screen text (from frame 0; long-form ≤ 6 words; 9:16: `pipeline/hook.md`):** <bold claim or result>
`[B01 | mm:ss–mm:ss | HEAD]` · "<hook: one direct question or promise, with a **power word**>? //" → <cue>
`[B02 | mm:ss–mm:ss | HEAD]` · "This is <Series>, number N." → SeriesTag `<Series> · #N` (series episodes only: delete for a one-off)
`[B03 | mm:ss–mm:ss | SPLIT]` · "<one-line pitch: what it is, who it's for>" → whip-cut to `work/clips/<clip>.mp4`, UrlPill `<url>`

## What it does (one beat per feature)
Beats: `[Bnn | mm:ss–mm:ss | HEAD, FULL or SPLIT]` · spoken text → visual cue (trigger word in quotes). IDs are `B01…`, unique and in order across the whole script; a Hindi twin and the scene cues use them. The state tag is the layout plan (`brand.md` Layout); Claude may improve it (`CLAUDE.md`, Creative direction).

`[B04 | mm:ss–mm:ss | SPLIT]` · "<feature, user's view / with one **power word**>. //" → screen `assets/<shot>.png`, Ken Burns to <region> on "<word>"
`[B05 | mm:ss–mm:ss | FULL]` · "<feature>" → Highlight <region> on "<word>"

## How it works
`[B06 | mm:ss–mm:ss | SPLIT]` · "<architecture in one breath>" → FlowDiagram `<A → B → C>`, travelling dot; IconRail <stack>
`[B07 | mm:ss–mm:ss | FULL]` · "<hardest problem + result>" → Counter / BarCompare + Stamp

## Close (`CLAUDE.md` → House numbers)
`[B08 | mm:ss–mm:ss | HEAD]` · "<one-line recap: the payoff of the hook>" → full frame
`[B09 | mm:ss–mm:ss | HEAD]` · "Bye bye, sayonara!" with a wave
**End card** (5 s) → EndCard

## Trailer order (if any)
`B01 → B02 → B03 → B04 → B07 → B08 → B09 → end card`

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
