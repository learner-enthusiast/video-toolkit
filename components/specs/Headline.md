# Headline

**Purpose:** a big editorial headline ("How RAG really works").

## Hook mode (`HookHeadline`, code: `components/code/Headline/Headline.tsx`)
The mute-proof hook of a 9:16 reel. Rules (words, timing, swap, safe zone): `pipeline/hook.md`. The title mode below is separate and has no saved code.

**Props:** `lines` (the author's breaks, a preference), `accent` (a phrase inside one line), `swap` `{lines, accent, at}`, `end` (frames; `hookEndFrame(swapAt, wanted)`), `swapSlide`, `rect` (frame px; default the symmetric safe column), `fit` (from `useHookFit`). Content only.

**`HookStack`** (the hook beat's top half): the same props minus `rect` / `fit`, plus `visual` (a node, or `(rect) => node`). It draws the SPLIT card and stacks headline + visual in one `column`: headline from y 288, the visual gets the rest, 36 px kept at the bottom. A box-aware child reads `useBox()`. A swap never moves the visual.

**Look:** a theme card (surface, border, radius, shadow) shrink-wrapped to its text and centred on x 540, from the rect's top. Lines are balanced and auto-sized 112 → 52 px by `fitHeadline` (`BoxLayout.md`); it throws below that (no word or line limit, `pipeline/hook.md`). Three lines are capped by height, so they are set clearly smaller than two. The accent follows the brand's caption highlight (theme `captionHl`: accent block, or accent text).

**Motion:** none on entry (settled at frame 0) · one short spring scale on the swap · slides up and fades over the 8 frames before `end`.

**Preview:** `Preview-HookStack` (saved as `preview.png`), `Preview-HookHeadline`.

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
