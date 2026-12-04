---
code: components/code/worlds/_base/WorldStage.tsx
---
# World base

**Purpose:** what every world kit shares, so a world re-frames, moves and shows states the same way. Index: `components/worlds.md`. Motion rules: `pipeline/motion.md`.

## Canvas and camera
- A world is a large logical canvas in world px. `WorldStage` moves it with `camera()` (`anim.ts`) and `cameraCss`-equivalent maths; it never remounts between beats.
- **Shots**, not coordinates: `{at, focus, pad?, maxZoom?, minZoom?, dx?, dy?, anchor?, dur?, ease?}`. `focus` is a box id, a list of ids, a box, or `overview`. `at` is the cue frame where the move starts. The camera is computed from the focused box and the framing rect (`framing.ts`: `fit`, `frameWorld`). An unknown id throws.
- **Framing:** `FRAMES_9x16` (FULL: safe rect 90..990 x 200..1440, centred on x 540; the right rail is checked by zone, `pipeline/hook.md`; SPLIT: the ReelSplit card 972x975). Text-heavy worlds (CodeMorph, DataStructureCanvas, SequenceWorld, ArticleWall) default to `FRAMES_9x16_TEXT`, the full 972 px between the 5% margins, so type stays ≥ 28 px. `FRAMES_16x9` is long-form only.
- **Per-state framing:** a shot's `split: {focus?, pad?, …}` replaces those fields while the world is in the card. The card is much smaller: frame less there.
- **FULL ↔ SPLIT:** `layout: [{at, state}]`. The world **re-frames** into the card (camera and rect blend over 14 frames, ease-in-out); it never shrinks as a card. Below the card is transparent, for my docked head.
- **Overview:** `overview` forces the whole-world framing. Render it on the composition's **final** frame (an `-Overview` composition of the same length with `overview`, still at `--frame=<last>`), when everything is built: that still is the thumbnail or carousel scene. The last shot of an act is usually `{focus: 'overview'}` too.
- Neighbouring things cut by the frame edge are normal in a close shot. What the shot is about must be whole: focus every box the line needs.
- `hud` draws in screen space, above the world.

## States (`states.ts`)
`idle` · `active` (accent2) · `hit` (accent, glow) · `miss` (dim grey, **no** warning mark: a miss is normal, and its cost is shown as the slower trip that follows) · `stale`, `failure` (dim grey + the warning mark; failure also jolts) · `overload` (accent2 pulse + warning) · `dim`. The warning mark is for stale, failure and overload only. `still: true` on an overload flashes once and holds (no looping pulse). One table for every brand: brand 1 good = orange and bad = dim grey + orange warning; brand 2 good = green, warning amber; brand 3 cyan. Never a hard-coded red or green.

## Packets (`paths.ts`)
`edgePath` (a cubic between facing sides, `bend` for a second edge), `pointAt` (`@remotion/paths` point-at-length), `packetFrames(latencyMs)`: 1 ms = 9 frames, 40 ms = 23, 2 s = 39, capped 9–48, so speed shows latency. `dur` overrides it to land on a word.

## Rules
- Colours, fonts, radius, border, shadow: `theme.ts` only. No per-brand copies.
- Time: cue frames only. Spring or ease-in-out only.
- Pure per frame (state is a fold over the data up to `f`), so frames render in any order.

## Gotchas
- A SPLIT safe rect as wide as the card puts text on its border: it is inset 36 px.
- Time a layout switch so no step, camera move or quote exit lands inside the 14-frame morph.
- A focus box whose size changes in one frame makes the camera jump: ease the box with whatever is growing.
- Start the camera shot before the thing it follows appears (about 4 frames), or the new node draws half off screen.
- Reserve a late panel's room from the start; swapping layouts (row to column) mid-shot jumps. Cross-fade two overlaid layouts instead.
- A last shot equal to the framing before it is a 1 s dead hold: end on a real move or drop it.
- A packet label that rides its dot covers the nodes at both ends and a 1 ms packet is unreadable: park it mid-wire for ≥ 24 frames.
- An overview still at frame 0 misses everything that joins later, and `<Freeze>` inside a `<Still>` doesn't move the frame: render the last frame.

**Added for system-design-of-ai/12-Tokenizer-V2** (old props keep working): bg; LayoutKey cut.
