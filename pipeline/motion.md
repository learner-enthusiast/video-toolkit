# Motion

**Goal:** one continuous explanation, not a deck of cards. Timing, easing, choreography and the Disney principles come from the `motion-design` skill; this file is only the toolkit's rules. `CLAUDE.md` and `brand.md` win.

## Rules
- **Plan by acts, not beats.** A run of beats about one idea is an act: it lives in one world (a map, a big canvas, a `Scene3DWorld`) and the camera moves instead of cutting. Script cue: `[B08–B13 | FULL | WORLD: kolkata-map]` (`components/specs/layout-states.md`, WORLD beats).
- **Continuity.** The next beat grows out of the last one: a morph, a match cut or a camera move. A hard cut is a choice: use it on purpose and log why (a state switch that also hides a jump cut counts; say so).
- **Every transition has a type:** camera move, morph, match cut, a vendored transition (`WhipPan`, `PushThrough`, `VenetianBlinds`, via `Transit`), the brand layout wipe, or a logged hard cut. **No plain fades between scenes.**
- **Primary motion.** Every FULL and WORLD beat names it in the storyboard: what moves, from where to where ("camera: whole city → the Howrah cell"). "Things pop in" is not a primary motion. One at a time; supporting motion stays quieter.
- **Motion blur** on fast camera moves and whips: `FastMove` (`animMotion.tsx`) around stateless DOM/SVG only (`WhipPan` blurs itself; never wrap video or `MapWorld`).
- **SFX** on hits, per `pipeline/sound.md`. A camera move is silent unless it is a whip or a layout switch.
- **Time** comes from word cues. `spring()` or ease-in-out only, never linear, never a library's own clock (`flyTo`, `easeTo`, CSS transitions, `requestAnimationFrame`).

## Storyboard columns
`world` (its name, or `—`) · `camera / primary motion` · `transition in` (type from the list above) · `components inside the world` · `ref card` (`motion-refs/`, or `—`). Which world fits a line: `pipeline/visual-grammar.md`.

## Tools
| Need | Use |
|---|---|
| A stage for a whole act | a world kit (`components/worlds.md`); its `shots` drive `camera()` |
| Pan, zoom, rotate over a flat world | `camera()` + `cameraCss()` (`anim.ts`) |
| Line draws on · shape becomes shape | `draw()` (`anim.ts`) · `morph()` (`animMotion.tsx`) |
| Real streets | `MapWorld` (scaffold `--maps`; `remotion-maps` skill) |
| Depth, a flight between parts | `Scene3DWorld` (`remotion-bits` skill) |
| A still the camera explores | `ZoomPanFrame` |
| More transitions or a text reveal | vendored first, then the `remocn` skill |

## Motion tests (the one Compose gate, before any full render)
- **3 clips, 4–8 s each, 540x960**, of the beats with the hardest motion: the hook and the two strongest world/camera beats (the prompt's choice wins). They replace the 3 approval stills (the hook clip covers frame 0).
- Render through `gpu-run` from `work/` (or `work/v2/`): `tools/motion/motion_test.sh <config>` renders each clip and its **motion strips** (`tools/motion/motion_strip.py`: one frame every 3 frames across each transition and camera move, tiled, times burned in).
- With `full_beats` or `geometry_beats` the run also writes the fill check and geometry lint (`pipeline/fill-check.md`): fix `GEOM FLAG`s first, then give `qa/fill_check.json` to the director with the strips.
- The `creative-director` reviews the strips first and returns `clip · what · severity · fix` (pops, jank, overshoot, dead holds, things appearing at once). Fix the blockers, re-render, then send me the **clip paths** (autopilot: `GATE motion <clip> <clip> <clip>`). I watch the clips; under autopilot no reply within 3 minutes means OK (`stills=approved (auto-approved (timeout))`, `pipeline/autopilot-stage.md`), then render. Bigger creative changes don't wait: list them in the summary (`work/autopilot/flags.md`).
- A strip can't show shimmer, judder or timing against my voice: watch the clip for those, and never report a clip as smooth from its strip alone.

## Gotchas
- Strip tiles are quarter size: measure type size on a full-size still before calling it unreadable (floor 28 px).
- A strip frame every 3 frames hides 1-frame flashes: also run `tools/motion/motion_strip.py --every 1` across any cut that looks suspect.
- Keep the outgoing node visible until the incoming node is opaque; switching to a zero-opacity pop-in exposes a blank frame.
- Test clips need the voice: `motion_test.sh` muxes `audio/voice.wav` (+ `sfx.wav`) slices into each clip; the render itself is silent.
- In a shell loop over clips, every `ffmpeg` needs `-nostdin` (or `< /dev/null`): it ate the next clip's name from the loop's input.
- Remotion's bundler doesn't follow a symlinked media file in `public/`: copy it (folder links such as `icons` work).
- A free tile server can stall mid-render: `MapWorld` retries a frame twice, then fails. Re-run only that comp (`render_chain.sh Main`).
- A packet is only seen on a wire the shot frames whole: check a still mid-travel; don't route it on a side loop that leaves a close shot.
