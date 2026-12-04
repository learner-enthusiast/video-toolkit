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

**A fill flag** goes to the `creative-director` with the motion strips: re-lay the beat out for the tall box, move it to SPLIT, or add its missing layer. **Never add decoration.** A beat meant to stay sparse is explained in `log.md`.

## Gotchas
- Geometry reads settled chrome only: mark a card once its spring has landed, and list a frame where it has (not mid-switch).
- The render page parks the composition at y -999999 in a fixed container: measure boxes from that container, not the viewport.
- A pass means "not empty", not "good": one tall object can pass with no payoff. The three-layer test (`pipeline/visual-grammar.md`) still applies.
- A world node with tall designed `content`: `fillBox` its readable parts, not the node box, or every dive into it reports the caption band.
