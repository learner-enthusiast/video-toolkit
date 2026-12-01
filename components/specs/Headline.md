# Headline

**Purpose:** a big editorial headline ("How RAG really works").

## Hook mode (`HookHeadline`, code: `components/code/Headline/Headline.tsx`)
The mute-proof hook of a 9:16 reel. Rules (words, timing, swap, safe zone): `pipeline/hook.md`. The title mode below is separate and has no saved code.

**Props:** `lines` (1–2), `accent` (a phrase inside one line), `swap` `{lines, accent, at}`, `end` (frames; `hookEndFrame(swapAt, wanted)`). Content only.

**Look:** a theme card (surface, border, radius, shadow) spanning the safe width from its top edge; the brand's headline font in the text colour, one line per entry, auto-sized 112 → 52 px (it throws below that; there is no word or line limit, `pipeline/hook.md`). The accent follows the brand's caption highlight (theme `captionHl`: accent block, or accent text).

**Motion:** none on entry (settled at frame 0) · one short spring scale on the swap · slides up and fades over the 8 frames before `end`.

**Preview:** `Preview-HookHeadline`.

## Title mode (spec only)

**Props:** `text`, `emph` (words in italic orange), `at`, `out`, `size`.

**Look**
- Instrument Serif Italic, orange, 110–140 px in a 972 px card; non-emphasised words may be near-black Instrument Serif regular.
- Max 3 lines, centred in the card, inside the 5% margin.

**Motion**
- Words rise 24 px and fade in, staggered 4 frames; an orange underline swash draws under the emphasised word.

**Gotchas**
- Measure line width; wrap before the card edge, never shrink below 96 px.
- Brand: no red/green; bad = dim grey #8A857C + orange warning mark, good = orange #E4572E (`brand.md`). No emojis.
- All timings trigger on spoken-word frames (`at(phrase)`), never fixed times; every element has an exit (`out`). Motion is spring or ease-in-out only.

**Added for system-design-of-ai/12-Tokenizer-V2** (old props keep working): swapSlide; maxWords (no longer used).
