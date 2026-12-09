---
id: d22f9faf
url: https://instagram.com/p/DgIY7aby3tR
range: whole reel (0-3120, 104.0 s)
---
# d22f9faf · Dark evidence-led explainer: each board's object changes state on the word, real blog page flashed between

## What moves
- Same board grammar as e844d039 (kicker + headline, objects added per phrase), but on a near-black scrim with the presenter faintly visible underneath, and ~90% of the reel on boards. New vs e844d039 below.
- Hook object is an app moment: a phone outline draws in (f51→f85), grey user dots appear, then a red radius circle grows with a "Maximum distance" slider under it, slider and circle moving together (f136→f187); a profile card flips up inside the phone (f221).
- Counter-driven mechanisms: a yellow scan line sweeps left to right over a dot field, dots turn yellow behind it while "profiles checked" counts 0 → 1,000,000,000 (f357→f408); "scanned per request" counts to 75,000,000 while a latency bar fills orange→red and gets a "slow" tag (f731→f816); index rows fill one by one, then a yellow highlight runs down the rows (f646→f714).
- Grow-from-one: a single "shard 6" card scales out into a 2×3 grid (f884→f901); grey dots then recolour per region with a region label per shard (f1020→f1054). Same move for the S2 grid: numbered cells appear, then a red Hilbert path draws through them and cells 21/22 light up (f1292→f1360).
- State on the object (Failure row): three tall bars turn red with a glow and "overload" labels, short ones get "empty" (f2312→f2346); then bars re-pack into equal coloured shard blocks with a ✓ line (f2414→f2499). The 1x bar later grows into a big green 20x block (f2805→f2873): the payoff is the bar itself.
- Migration: a user tile slides from the Delhi shard card to the Goa card along a drawn arrow (f2584→f2635), then "New people can see you" appears under the target.
- Recap: rows stack one per phrase with a short connector drawn between, the last row tinted in the app colour (f2975→f3094).

## Camera
- No camera moves on boards; the face shots alternate framings (f2924 close, f2958 wider), a cut-cover zoom.

## Transition in and out
- Face → board: an iris: a black disc with a red rim opens from the lower frame over the face (f34, f2108), then the board is there.
- Board → board: a horizontal push, old board out left while the next kicker enters right (f255, f867, f1938, f2397, f2533, f2703, f2771).
- Evidence card in: the captured page arrives grey and dimmed, then brightens to white in place (f1122→f1139, f1173→f1190, f1411→f1428), then the marker sweeps.
- Board → face: hard cut (f408→f425, f2057→f2074, f2907→f2924).

## Timing (frames at 30 fps)
- Strip tile = 17 frames (~0.57 s): easing, overshoot and stagger spacing are not resolvable, only rhythm.
- Face: hook 0–45 f, then three short face stretches of ~50–70 f. Boards ~170–400 f each (6–13 s), ~13 boards in 104 s.
- Counter runs ~50–85 f; dim→white evidence ≤17 f; each marker phrase ~17–34 f, a second phrase in a second colour (yellow then green, f1530→f1547).

## Rebuild in our toolkit
- World: **SystemCanvas** as the spine (shard nodes, node `content` dot grids, states for overload/empty, packets for the migrating user), opened by **StageStack** for the phone-radius hook; evidence via `EvidenceCard` in the world's `hud` (`sweep`, `dim` for the grey-to-white entry, `shot.underline`). Keep the world mounted and fly the camera between shards / grid / bars instead of pushing to new boards.
- Helpers: `draw` for the phone outline, Hilbert path, connectors and arrows; `tween`/`ease` for scan line, slider + radius together, bar fills; `Counter` ✓ for the profile/scan counts; `enter`/`life` for rows, set each element's `at` to its cue word; `morph` for one card → grid and 1x bar → 20x block; `popIn` for "overload"/"empty" labels; `BarCompare` ✓ for 1x vs 20x; `Recap` ✓ for the closing chain.
- Iris face→board: our kit has no iris transition (`Transit` takes vendored/`slide`/`wipe` and can't wrap the face video): needs new code (a `clipPath: circle()` driven by `ease`). `WhipPan` ✓ / `PushThrough` ✓ cover the board push.
- Grammar rows: **Evidence** (dim-to-bright entry, marker phrase by phrase, source line under the card), **A huge number** (counter plus the scan sweep as its physical picture), **Failure** (overload as a state of the bars).

## Do not copy
- Their app's logo, flame mark, brand red, the near-black scrim look, the Tinder blog screenshots, the word-by-word block captions with blur-in, the presenter and room. `brand.md` decides look and captions.
- Avoid: a fresh board every ~8 s (our "new card every beat"), and long un-cropped blog paragraphs (crop to the sentence).
