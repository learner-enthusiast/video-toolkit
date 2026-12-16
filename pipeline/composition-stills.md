# Composition: still-time gotchas

For `pipeline/composition.md`, when rendering stills.

**Gotchas**
- `tsc` skips cue phrases: run `resolve_cues.py --src src`, then one half-scale still per scene from one bundle, inside its window, not N frames after a trigger.
- A block that flies outside its card (a rejected request) must still land inside the camera shot; still it at rest.
- End-card links panel: top ≥ face centre y + 0.75 × face width (face track); check the last frame.
- `renderStill` ignores `remotion.config.ts`: give `bundle()` a `webpackOverride` (`resolve.symlinks: false`).
- `FootCap` is one line: ≤ 40 chars at 34 px (≤ 30 at 44 px); check a still after each footer's trigger.
