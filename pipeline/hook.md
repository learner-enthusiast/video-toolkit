# Mute-proof hook (9:16 reels)

**Goal:** Instagram opens muted and Shorts has no feed thumbnail. A viewer with the sound off must understand the first 3–4 s and stay (Shorts "Viewed vs swiped away", IG 3-s hold). This file is the only copy of these rules. Long-form (> 3:00) is not covered: its text hook is ≤ 6 words from frame 0.

## Rules
- **One edit for both platforms.** No separate Instagram and YouTube versions.
- **Spoken hook:** one direct question or promise line, not a story or scene. In a series, any scene comes after the series number.
- **Frame 1 (0.0 s) is SPLIT:** headline on top, my face below speaking the audio hook.
- **The headline is settled at frame 0.** No word-by-word reveal, no fade-in, no entrance move.
- **One glance, no hard word or line limit:** muted, the headline makes it obvious at first glance what the video explains and why it matters, in the fewest words that stay complete; never a paragraph a viewer has to re-read. The swap is its own block.
- **Promise, don't describe:** state the question or the stakes ("Why doesn't your wifi die?"), not the topic ("How Zoom works").
- **One thing to read:** burned-in captions are hidden while the headline is up. They start at the word being spoken when it leaves, even mid-sentence. The SRTs still hold every line.
- **Swap (optional, once):** at 3.0–4.0 s the headline may change to a second block ("3 designs. 1 survives.").
- **End:** 4.0 s without a swap. With one, the later of 4.0 s and swap + 1.2 s. The headline exits and the hook is over.
- **The visual shows the tension:** the graphic behind or below the headline shows the problem (a 100-tile call grid with wifi at full bars), not only my face. It moves within the first second.
- **Accent phrase:** one per block, drawn like an accent-highlight caption word in the active brand.
- **Series badge:** hidden during the hook. It appears when the headline leaves (or on the tag's first word, if later) and stays ≥ 1.5 s, even if the tag has been said (`seriesTagWindow`).
- **Trailer:** if it opens on the hook beat it reuses this hook; otherwise its first beat gets its own, under the same rules.

## Safe zones (1080x1920, px)
For the **headline and every burned-in caption, for the whole video**. In code: `components/code/safeZone.ts`.

**Chrome is always centred on x 540** (cards, headline box, panels: left margin = right margin). The right rails limit readable content **by zone**, not the whole frame. A centred card that would put readable content in a rail shrinks on both sides; it never shifts left.

| Zone (content's bottom edge) | Readable x | Centred width |
|---|---|---|
| y 288–1100 | **65–1015** | 950 |
| y 1100–1152 (action column: YouTube 192 px) | 65–**888** | 696 |
| y 1152–1248 (Meta lower right, 21%) | 65–**853** | 626 |

Nothing readable above y **288** or below y **1248**.

Sources, read 2026-11-30: YouTube https://support.google.com/google-ads/answer/9128498 (values on its safe-zone diagram) · Meta https://www.facebook.com/business/help/980593475366490 (values on its diagram). Both are **ad** guides; I found no official guide for organic posts, so treat these as the cautious bound. Applying YouTube's 192 px right margin only from y 1100, where the app's action buttons are, is our decision, not the guide's. Re-check when a platform changes its UI.

**Captions** (brand colours and style stay as in `brands/`):
- Centred at x 540, at most 620 px wide, so they clear both right limits. Shrink or break the page, never overflow.
- SPLIT: the strip between card and docked head. HEAD: lower third ending by y 1248, or above my head (y ≥ 440) when that would hit my face (compute from the face track). FULL: centred near y 1185; the card keeps y 1120–1248 free of key content.

## Cues in a script
Format: `components/specs/layout-states.md`, Hook cue. `HOOK TEXT:` uses `/` for the line break and `**…**` for the accent phrase. `HOOK SWAP @3.8s:` and `HOOK VISUAL:` are optional lines. None of these are spoken: the parsers skip them.

**No `HOOK TEXT` line:** write one from the script under these rules, list it in the storyboard's "Creative take" and flag it in the summary (`work/autopilot/flags.md`); don't wait.

## Build
- Component: `HookStack` (headline + visual) or `HookHeadline` alone, in `components/code/Headline/Headline.tsx` (spec `components/specs/Headline.md`). Theme from `theme.ts`; no per-brand copy.
- `end = hookEndFrame(swapAt)`. Pass `[0, end]` to the captions' `hideRanges`.
- **Storyboard:** the hook beat is the first row, with its HOOK TEXT, swap and visual, and is always one of the 3 motion tests (`pipeline/motion.md`), which cover frame 0.
- **Hindi twin:** same headline and graphic, in English. Only the cue frames for swap and end move to the Hindi transcript; the end rule above still applies.

## Mute test (QA, before the final render and again on it)
1. Write `work/config/hook.json`: `{"lines": [..], "swap_lines": [..], "swap_s": 3.8, "end_s": 5.0}` (no swap: leave both swap keys out; `"timeline"` defaults to `remotion/public/data/timeline.json`).
2. Render the first 5 s (a draft render is fine), then from `work/`, as a heavy job: `gpu-run vt-python tools/qa/mute_test.py <video> --config config/hook.json` (add `--brand <n>` to label the report and check the theme's hook colours ≥ 3:1; `--brand <n>` alone, without a video, runs only that token check; `--overlay` to check the 0.0 s still under both platform overlays in `icons/ui/overlays/`).
3. It writes `work/qa/mute/`: `mute_5s.mp4` (no audio), stills at 0.0, 1.0, 2.0 and 4.0 s, and `report.json`. It checks: headline readable at frame 0 (a block over 14 words or 3 lines is a warning for `vision-qa` to judge, not a failure), no spoken words on screen during the hook, headline inside the safe zone, and headline contrast ≥ 3:1 in the rendered brand. With `swap_s` ≤ 4.0 the 4.0 s still must show the swap.
4. `vision-qa` then judges the four stills: can a muted viewer tell, in one glance, what costs, breaks or happens and to whom, does the visual show the tension, is there one thing to read, is anything over my face.

A failure of either is fixed before the final render.

## Upload
The social JSON reminds me to set the YouTube Shorts thumbnail frame by hand (`pipeline/social-copy.md`).

## Gotchas
- OCR also reads text inside the hook graphic: keep its labels short and different from the words being spoken, or the caption check flags them.
- The headline picks balanced lines, which can break mid-sentence and override `/`: read the frame-0 still, and reword or rebalance the HOOK TEXT.
- A hook visual must be settled at frame 0: key its entrance (fades, bar grows) before frame 0, or the frame-0 still shows an empty slot (Brand 4 proof).
- `mute_test.py` OCR can read "AI" as "Al" and fail "headline readable": confirm in `qa/mute/ocr.json` and the stills before changing the headline.
- `config/hook.json` takes only the step 1 keys and `timeline`: keep composition props (accent word) in `hook.tsx`, or `mute_test.py` exits on the unknown key.
- Contrast crops use the rendered still's dimensions (motion drafts are half-size); safe-zone checks use the canonical 1080×1920 coordinates.
