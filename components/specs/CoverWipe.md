---
code: components/code/CoverWipe/CoverWipe.tsx
props: "kind (iris | dot | static | pills), at, dur, cx, cy, w, h, pills"
variants: "iris: a ringed hole closes to dark and opens on the next scene · dot: an accent dot grows to cover, then opens as a hole · static: a ≤ 10-frame TV-noise burst · pills: a column of rounded pills sweeps across"
last_used: —
---
# CoverWipe

**Purpose:** a transition that works over anything, including my face video, `OffthreadVideo` and `MapWorld`: it is a full-frame layer **on top** that covers the cut, so the scenes underneath just switch hard at `at`. `Transit` can't do that (it wraps stateless scenes). Seen in `motion-refs/cards/d22f9faf.md` (iris), `aae30f93.md` (dot iris), `26f012f3.md` (TV-static cut) and `e5976e96.md` (pill column).

**Use:** put it as the last child of the composition (above captions only if the captions also switch at the cut; otherwise below them). The scene underneath changes at `at`; the wipe is fully closed on that frame.

- **`kind`**
  - `iris`: an `inkFill` cover with a round hole and an `accent` rim. The hole closes on `cx, cy` (default the centre) until `at`, then opens again on the new scene.
  - `dot`: an `accent` dot pops at `cx, cy` and grows until it covers the frame at `at`, then a hole opens from the same point.
  - `static`: TV noise with scanlines ramps in, peaks on `at` and is gone after `dur` (default 8; keep it ≤ 10). Noise changes every frame only while it plays.
  - `pills`: a column of rounded pills (`pills`, default 7) in `accent`, `accentMid` and `inkFill` sweeps in from the right, covers the frame at `at`, and leaves to the left. Each pill trails the one above by 1 frame.
- **`dur`:** the whole transition, centred on `at` (defaults: iris 18, dot 18, static 8, pills 20).
- **`w`, `h`:** default the composition size.
- **Rules:** the cut under it must land exactly on `at`. A transition is a hit: one SFX (a whoosh; static gets its own noise burst) per `pipeline/sound.md`. No fades. Use one kind per video as the house transition; mixing kinds reads as noise.
