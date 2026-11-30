# Fill check

**Goal:** catch FULL beats that look empty, by pixel maths (no model, no image reading). Tool: `tools/qa/fill_check.py`.

**Do**
- List every FULL beat under `full_beats` in `work/config/motion.json`: `{"id": "B03", "from": 90, "to": 240, "cues": [96, 150]}` (composition frames).
- Motion tests run it themselves (`tools/motion/motion_test.sh`). Final QA, from `work/`: `vt-python tools/qa/fill_check.py <final> --config config/motion.json`.
- It samples each beat's middle frame and one after each cue (12 frames, once the entrance has landed), removes the brand's background and grid, and measures the content inside the FULL safe area.
- **Flags:** content < 60% of the safe height, or < 25% of its area, or an empty band > 300 px (the caption band is ignored). One failing sample flags the beat. Thresholds: `tools/qa/fill_check.json`; per video, a `"fill"` object in the config.
- **Output:** `work/qa/fill_check.json` + one line per flagged beat. A beat no video covers is reported, never passed.

**A flag** goes to the `creative-director` with the motion strips: re-lay the beat out for the tall box, move it to SPLIT, or add its missing layer. **Never add decoration.** A beat meant to stay sparse is explained in `log.md`.

## Gotchas
- A pass means "not empty", not "good": one tall object can pass with no payoff. The three-layer test (`pipeline/visual-grammar.md`) still applies.
