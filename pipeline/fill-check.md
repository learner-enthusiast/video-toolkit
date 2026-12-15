# Fill check and geometry lint

**Goal:** catch FULL beats that look empty, by pixel maths (no model, no image reading). Tool: `tools/qa/fill_check.py`.

**Do**
- List every FULL beat under `full_beats` in `work/config/motion.json`: `{"id": "B03", "from": 90, "to": 240, "cues": [96, 150]}` (composition frames).
- Motion tests run it themselves (`tools/motion/motion_test.sh`). Final QA, from `work/`: `vt-python tools/qa/fill_check.py <final> --config config/motion.json`.
- It samples each beat's middle frame and one after each cue (12 frames, once the entrance has landed), removes the brand's background and grid, and measures the content inside the FULL safe area.
- **Flags:** content < 60% of the safe height, or < 25% of its area, or an empty band > 300 px (the caption band is ignored). One failing sample flags the beat. Thresholds: `tools/qa/fill_check.json`; per video, a `"fill"` object in the config.
- **Output:** `work/qa/fill_check.json` + one line per flagged beat. A beat no video covers is reported, never passed.

**Box checks** (no image reading; add `--remotion remotion`, or `--boxes <file>`; motion tests do it)
- Components mark what must be read with `fillBox('key' | 'payoff', id)` (`layout/FillProbe.tsx`); the real on-screen rects, camera and scale included, are read from the render page (`tools/qa/layout_boxes.mjs`).
- Add `"comp"` (the composition) and `"payoff_cues": [frames]` to each beat.
- **(a)** at each payoff cue a visible payoff box is wholly inside the FULL safe area (a payoff listed but not measured is flagged). **(b)** no key or payoff box enters the caption band, y 1120–1248.
- A new FULL component marks its content, or (b) reports `no marked boxes` for its beat.

**Geometry lint** (`tools/qa/geometry.py`, same run and probe; no model)
- List SPLIT and hook beats under `geometry_beats` (`full_beats` shape, or `{"id", "comp", "frames": [..]}`); FULL beats and frame 0 of the opening clip are included. Report key `geometry`, lines `GEOM FLAG`.
- Chrome (cards, headline, panels) is marked `fillBox('chrome', id, {parent?, hug?})`; `hug` = shrink-wrapped; `slot` = an undrawn layout rect (what is in it may fill it).
- **Flags:** left and right margin differ > 2 px (in its container, else the frame) · stacked siblings' edges differ > 2 px · bottom gap < 24 px · sibling overlap · a key or payoff box in a right rail (`pipeline/hook.md`).
- Run in motion tests and final QA. **Fix every flag before calling `vision-qa`:** Opus never spends a pass on alignment.

**Layout QA for every element** (`geometry.py`, same run and probe; thresholds in `tools/qa/fill_check.json`)
- **Roles:** `fillBox(role, id, {src, file, pan})` with `card`, `capture`, `pill`, `badge`, `stamp`, `sticker`, `text`, `logo`, `facecam`, plus `key`, `payoff` and `chrome`. Shared components tag themselves (`Logo`, `Tag`, `UrlPill`, `SourceChip`, `Stamp`, `ProviderNode` badge, `EvidenceCard` and `ArticleWall` pages); prompts never mention it. Every box also reports the smallest text inside it (`font`, px on screen).
- **`src`:** normal boxes inherit the beat. **Extras** (`badge`, `stamp`, `pill`, `sticker`, Lottie/emoji accents) carry their own: a cue id (`B07`) or a Creative-take id (`CT3`, the row number in `work/storyboard.md`); `house:series` for the series badge.
- **Frames:** each beat's middle, one after each cue and the last frame before its exit (`last_frame_margin`). A beat's `"moving": [[from, to]]` (a transition's own movement) skips the bounds check there; a capture tagged `pan` (`ScreenshotKenBurns`) may pass the frame edge while it moves.
- **Flags** (one `GEOM FLAG` line each, e.g. `B02: pill "date" outside the safe area (x=-12px) (f180)`):
  - a readable box (text, capture, logo, key, payoff, extras) outside x 65 → the zone's right limit (`pipeline/hook.md`), y 288–1440 (`readable`); a card, chrome or facecam box cut by the frame edge;
  - a `pill`, `badge` or `stamp` over a `text`, `capture` or `logo` box (its own children excepted);
  - text under `min_text_px` (30 px at 1080x1920; captions keep their own size);
  - an extra with no `src`, or one that is not a cue or Creative-take id;
  - a SPLIT beat (`"state": "SPLIT"` in `geometry_beats`) with an empty band over `max_empty_band_px` inside its card, from the boxes (grid and pattern are never boxes);
  - a capture shown larger than its captured size, its text (`text_px` × on-screen scale) under `min_text_px`, or a full-page capture the prompt didn't ask for.
- **Captures:** `tools/capture_sources.mjs` (and any per-project capture script) writes `work/captures.json`: `file`, `type` (`element` | `full_page`), pixel size, `scale`, `text_px`, and `full_page_ok` only when the prompt's Web captures row says "full page". Element crops at 2x are the default.
- `--quiet` prints only flag lines: nothing on a pass. It runs in the `cpu` lane (`pipeline/delegation.md` §5) and never holds up the final render.

**When it runs and what a flag does** (no new stops)
- Compose: after the beat stills (`pipeline/qa.md`) and on the motion-test clips, **before** `vision-qa`. Deliver: on the final render's stills. Hindi twin: this scripted pass only; `vision-qa` only for beats whose layout changed.
- **After a fix, re-check with the scripted layout QA only** (fill, boxes, geometry); `vision-qa` sees only beats changed since its last pass. No check or gate is dropped: an unchanged beat keeps its earlier pass.
- On a flag: fix that beat only, re-render its segment (`tools/jobs/render_chain.sh --segments --dirty <beat>`) and re-check that beat. At most 2 automatic attempts per beat; then the safe fallback (remove an extra with no `src`, or scale the element into the safe area); still failing → flag the beat at the top of the summary (`- ! <beat> · …` in `work/autopilot/flags.md`) and go on. Only clipped text or capture content (a `CLIP` flag) is a `FAIL`. Log every flag and fix in `log.md`, one line each.
- **Evidence goes on the evidence:** a fact inside a capture is cropped to its paragraph and marked with the evidence underline on the sentence itself (`components/specs/EvidenceCard.md`, `underline`; SDAI #15), never a separate badge floated over the page.

**A fill flag** goes to the `creative-director` with the motion strips: re-lay the beat out for the tall box, move it to SPLIT, or add its missing layer. **Never add decoration.** A beat meant to stay sparse is explained in `log.md`.

## Gotchas
- Geometry reads settled chrome only: mark a card once its spring has landed, and list a frame where it has (not mid-switch).
- The render page parks the composition at y -999999 in a fixed container: measure boxes from that container, not the viewport.
- A pass means "not empty", not "good": one tall object can pass with no payoff. The three-layer test (`pipeline/visual-grammar.md`) still applies.
- A world node with tall designed `content`: `fillBox` its readable parts, not the node box, or every dive into it reports the caption band.
