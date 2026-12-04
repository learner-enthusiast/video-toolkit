# Handoff: layout-engine-01 (delete this file before the PR is ready)

### Handoff: Parts 1 and 3 done, Part 2 code written (not rendered)
**Done:** Part 1 and Part 3 committed. Part 2 (WIP commit): `layout/column.ts`, `layout/measure.ts`, `HookHeadline` rewired + `HookStack` (Headline.tsx), `@remotion/layout-utils` in the scaffold, `Preview-HookStack`, `tests/test_column.py`. 495 tests pass. Scratch scaffold + install worked; its tsc showed no error in the new files (only missing `--maps` / `timeline.json`).
**Decisions:** `FRAMES_9x16.FULL.safe` = {x 90, w 900}. Overlays are Mark Studios' third-party 1080x1920 safe-zone PNGs (no official ones found); the overlay check ignores their right margin above y 1100. IG buttons measured there start at y 970, above the briefed 1100: tell the user. Geometry `hug` boxes are centred, not edge-matched. No balanced split → the most even one, `balanced: false`.
**Blocked:** the auto-mode classifier denied a command with `npm i @remotion/layout-utils@4.0.541` in existing projects; not retried. Until installed, these fail to bundle HookHeadline: 13-voice-ai-latency `work/remotion`, 12-Tokenizer-V2 `work/en/remotion`, nearest-drivers `work/v2/remotion` (others, e.g. uber-live-location: tsc only). Ask the user.
**Next:** (1) render `Preview-HookHeadline` / `Preview-HookStack` and `preview.png` from a scratch scaffold; check `validateFontIsLoaded` + `fontStyle` really work in a render; run `fill_check --remotion` once to prove the geometry probe. (2) Before/after frame 0, voice-agent and Zoom hooks (befores = frame 0 of each `out/*_9x16.mp4`; Zoom's hook is custom `src/hook.tsx`, so its "after" = HookStack with the same lines, in a scratch comp). (3) CLAUDE.md Quality bar line (110 bytes headroom); specs `BoxLayout.md`, `Headline.md`; components index; `pipeline/hook.md` Gotcha; `docs/lessons.md`. (4) Delete this file, PR (don't merge); description includes the token items.

**Budgets (bytes of headroom):** `CLAUDE.md` 110, `pipeline/video-inspect.md` 2, `pipeline/composition.md` 2, `pipeline/hindi-twin.md` ~290; limit 10240.
**Earlier:** token items committed (`a6706e7`; story in `docs/lessons.md` → Token audit). Not pushed.

## The brief (verbatim from the user)

# Toolkit change: one layout engine + geometry lint + token audit

Repo: video-toolkit (main @ 61609df). Branch: `layout-engine-01`. Follow CLAUDE.md. Read only the files named below; do not bulk-read components/ or pipeline/.

## Part 0 · Measure tokens first (report before changing anything)
(Done; see above.)

## The three layout bugs (root causes already found)
- **Headline off-centre, white space on the right:** `components/code/safeZone.ts` sets `SAFE = {x0: 65, x1: 888}` (YouTube's 192 px right rail used over the whole frame). `HookHeadline` is drawn full SAFE width, so it is centred on x 476, not 540. Font fit only checks width against fixed line breaks, so unbalanced lines leave gaps.
- **Two stacked cards not aligned, no bottom margin:** the hook headline is placed in frame px from `SAFE`, while the graphic below uses the SPLIT card (`FRAMES_9x16_TEXT.SPLIT`, x 54–1026, safe 90–990) or hand-written `x/y`. Nothing knows the headline's real height, so the graphic below doesn't get "remaining height minus margin" and can touch the card's bottom edge.
- **Box left margin smaller than right (sometimes):** `FRAMES_9x16.FULL.safe = {x: 54, w: 900}` (centre 504), while `FRAMES_9x16_TEXT.FULL` is symmetric (54–1026). Worlds and cards using the non-TEXT framing sit 36 px left. "Sometimes" = whichever framing that scene happened to use, or hand-placed coords.

## Part 1 · One geometry rule (decision included)
- **Chrome is always centred on x 540.** Cards, the headline box, panels: left margin = right margin, always.
- **The platform rails limit where readable content goes, by zone, not the whole frame:** the right 192 px rail applies only from y ≥ 1100 (Shorts/Reels action column and the lower-right Meta zone); above that, readable content may use the symmetric column. If a centred card would put readable content in the rail, the card shrinks symmetrically; it never shifts left.
- Update `pipeline/hook.md` (Safe zones table → zone-based), `safeZone.ts`, and `worlds/_base/framing.ts` (make `FRAMES_9x16.FULL.safe` symmetric). Keep `CAPTION_BOX` as is (captions sit in the lower zone).
- Verify with a UI overlay, not assumption: download one current YouTube Shorts and one Instagram Reels UI overlay PNG (1080x1920), save to `icons/ui/overlays/` with source rows in `icons/icons.md`, and add `--overlay` to the mute test so the 0.0 s still is checked under both.

## Part 2 · Layout engine: compute first, then render
Add `components/code/layout/column.ts` (pure maths, no React) and extend `box.ts`; specs in `components/specs/BoxLayout.md`.
- `measureBlock(text, font, maxW)`: uses `@remotion/layout-utils` (`measureText`/`fitText`) after the brand font is loaded (`validateFontIsLoaded: true`). Add the package to the scaffold (`tools/scaffold_remotion.py`, per-project like Remotion).
- `fitHeadline(words, box, {minPx, maxPx, maxLines: 3, maxHeightShare: 0.32})`: try every line-break split of the words into 1–3 lines, keep splits where the longest/shortest line width ratio ≤ 1.35 (balanced), take the one with the largest font that fits width AND height; author line breaks from HOOK TEXT `/` are a preference, used if within 10% of the best size. Returns `{lines, fontPx, w, h}`. Box width = text width + padding (shrink-wrapped), centred on 540.
- `column(container, items, {gap: 24, padBottom: 36})`: stacks blocks top-down with one shared left/right edge; fixed-height items (the headline) take their measured `h`, flexible items (the hook visual, cards) share what's left; padBottom is always kept. Returns rects. Every component in a stack gets a rect; none invents `x/y`.
- Rewire `HookHeadline` to take its rect + `fitHeadline` result instead of `SAFE`, and add a `HookStack` (headline + visual in one `column` inside the SPLIT card).
- Add to CLAUDE.md Quality bar (one line, stay under the 9 KB lint): "Scenes get rects from `layout/` (column, Stack, Grid); never hand-written x/y for cards."

## Part 3 · Geometry lint (catch it with a script, not Opus)
Extend `tools/qa/layout_boxes.mjs` + `tools/qa/fill_check.py` (they already read real on-screen rects via `fillBox`) to run on SPLIT and hook frames too, and flag:
- `|left margin − right margin| > 2 px` for any card/headline vs its container (and vs the frame for top-level chrome),
- siblings in one stack whose left or right edges differ by > 2 px,
- bottom gap to the container < 24 px, or any overlap between siblings,
- readable box inside a rail zone.
Mark chrome with a new `fillBox('chrome', id)` kind. Run it in motion tests and final QA; a flag gets fixed before `vision-qa` is called, so Opus never spends a pass on alignment.

## Tests and docs
- Unit tests for `fitHeadline` (balanced split chosen, height cap, min size error), `column` (shared edges, padBottom kept), symmetric framings.
- Re-render the `_preview` stills for HookHeadline + 2 stacked cards; show me before/after stills at frame 0 of the voice-agent hook and the Zoom hook.
- One-line Gotchas in `pipeline/hook.md` and `pipeline/fill-check.md`; the story in `docs/lessons.md`. Keep every doc under its CI size budget.
- Open a PR; don't merge.
