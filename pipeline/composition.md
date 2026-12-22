# Composition (Remotion)

**Goal:** a Remotion project for this video only, built from the approved EDL, with only the components it needs.

**Setup**
- Scaffold with `vt-python tools/scaffold_remotion.py projects/<name> --aspect 9:16` (reel) or `--aspect 16:9` (long-form), with `--brand <n>` from `script.md` → `**Brand:**` (default 1), then `npm i` inside `work/remotion/`. Or create manually with `npx create-video@latest` if the scaffold is insufficient.
- Install the official Remotion skills (`/setup`). Follow them for APIs (`OffthreadVideo`, `Sequence`, `spring`, fonts, `staticFile`).
- The scaffold adds Google fonts, simple-icons and the motion packages. Only if the storyboard uses them: `--maps` (MapWorld), `--code` (CodeMorph, DataStructureCanvas), `--lottie` (LottieClip), `--stickman` (StickFigure).
- Copy media into `public/` (clips, screenshots, voice WAV); never point at `raw/` or `assets/`.

**Data in, not hard-coded**
- Build `public/data/timeline.json` (EDL segments, ordered beat IDs, output word times). Use `shared/Captions/Captions` with the timeline words and hook hide range per `pipeline/subtitles.md`. Add `face.json` from `components/specs/FaceTrackedCrop.md`.
- Every visual triggers on a word's output frame, never on a typed number. Scenes call `cue('B07.tableScan')` (`src/lib/cues.ts`); `beatAt('B07', 0.4)` covers a moment no word marks. No spoken words in TSX, and saved components take frames as props.
- Cue phrases live in `public/data/cues.json`: `{"B07.tableScan": {"beat": "B07", "phrase": "full table"}}`, with optional `from` (a frame or `"B07.other+5"`) and `"edge": "end"`.
- The trailer composition reads its ranges from `trailerRanges` (`public/data/trailer_ranges.json`, written by `tools/twin/trailer_ranges.py --beats "B01, B02, B05–B07"` or from the cue frames), and `export_cues.ts` uses the same ones.
- The video's one light grade is recorded in `work/config/grade.json` (`{"filter": "<ffmpeg filter>"}`) and applied to the working copy; a Hindi twin copies it.
- After every timeline step, from `work/remotion/`: `vt-python tools/captions/resolve_cues.py --src src`. It writes `cue_frames.json` and fails on a missing or ambiguous phrase. Renders rerun it (`--ensure`). Pre-cue projects keep `at()` and `tools/captions/check_phrases.py`.
- The voice is one continuous WAV on the output timeline; picture segments are cut separately (J/L cuts).

**Build**
- Colors, fonts, shape and FPS come from `components/code/theme.ts` (project scenes import it). The brand is `REMOTION_BRAND=<n>` in `work/remotion/.env`: change it only there, never in `theme.ts`. The Remotion CLI and Studio read that file; `renderStill`/`renderMedia` scripts must pass `envVariables: {REMOTION_BRAND}`. Check one still against `brands/brand-<n>.md`.
- Read the `script.md` cues. Choose components from `components/index.md` first (single rows: `grep -i '^| \[<Name>\]' components/index-full.md`; never read `index-full.md` whole), never bulk-read `components/`. For each component the cues need: if `index.md` marks it ✓, import `shared/<Name>/<Name>` (`src/shared` → `components/code/`) and set props, extending the library component with a new prop (old props keep working) when a variation fits; otherwise write its spec (`components/specs/<Name>.md`) first, then the code in the project. The library is the default, not a limit (`CLAUDE.md`, Creative direction).
- Wire the shared libraries when creating the Remotion project: symlink `public/icons` → `icons/` and `src/shared` → `components/code/` (relative links), add `Config.overrideWebpackConfig((c) => ({...c, resolve: {...c.resolve, symlinks: false}}))` to `remotion.config.ts` and `"preserveSymlinks": true` to `tsconfig.json`, so shared code resolves `remotion` from the project's `node_modules`. Use the Remotion version in `components/code/REMOTION_VERSION`.
- **Storyboard first, then my OK.** At Compose start, spawn `creative-director` with the project. It writes `work/storyboard.md`: a `## Review` section, the spine world and acts, 2–3 options per key beat with its pick, the **Creative take** list, the 3 motion-test beats, and one row per beat: `beat · length · state · world · camera / primary motion · transition in · components inside the world · evidence · ref card` (`pipeline/visual-grammar.md`, `components/worlds.md`). Until `log.md` has `storyboard=approved`, do only scaffold, timeline and caption data: no scenes, stills, sound map or motion tests. Autopilot: yield `GATE storyboard work/storyboard.md`. Chat: print the Review section and wait; my OK → `project_state.py record-approval <project> storyboard approved`; a comment → `creative-director` Revision mode, then ask again. A Hindi twin has no storyboard gate. Build from it; don't re-decide visuals. A row a world can't do: tell me. It reviews motion-test strips first.
- Write the punch/ratchet map with `/add-zooms` from the word timestamps: ~108% framing hiding each jump cut, applied in the composition. No add-zooms Ken Burns; slow pushes: Remotion ease-in-out. Long-form HEAD: say crop or `PresenterSplit` (`components/specs/layout-states.md`) and why.
- Use one geometry module for the three layout states (HEAD, FULL, SPLIT; `components/specs/layout-states.md`) on the 5% grid. A reel is 9:16 only: no 16:9, dual-aspect or landscape layout. Long-form (> 3:00): 16:9 TALK / SCREEN + BUBBLE map onto HEAD / SPLIT-style states. Components get rects, never invent positions.
- One composition per deliverable (trailer only if asked), sharing the beats.
- Sound: follow `pipeline/sound.md`.

## Creative direction process
What may and may not change: `CLAUDE.md` → Creative direction.
- Bring your take wherever it explains better or holds viewers: a sharper metaphor animation, a better reveal order, a cleaner diagram, a stronger transition, sound design, pacing, a visual callback, a punchier end card.
- **Process:**
  1. In the storyboard step, add a **"Creative take"** list: each idea, the beat it touches, and one line on why it helps the explanation or retention.
  2. Small improvements (polish, timing, SFX, transitions): just do them and list them in the project log.
  3. Bigger changes (a different visual concept for a whole beat, reordering beats, a new recurring motif): they go under the storyboard Review for my OK; one found after the approval: flag it (`work/autopilot/flags.md`) and go on.
  4. If my cue and your idea are close, use yours and mention mine as the fallback.
- Don't ask about every small choice. Be opinionated, then show me.

**Checks**
- Every stills or sheet check runs through the vision subagent (`pipeline/video-inspect.md`, Vision subagent). The 3 motion tests are my clips to watch (`pipeline/motion.md`).
- `npx tsc --noEmit` passes. Motion tests (`pipeline/motion.md`) pass before any full render.

**Gotchas**
- The take changes 1–2 frames before the word that starts a scene: at a hard cut, hold the old take until the scene starts, or one frame of the next take flashes.
- Before rendering any still, read `pipeline/composition-stills.md`; new ones go there.
- Code in a 972 px card is ≥ 28 px JetBrains Mono: wrap lines and drop trailing comments, don't shrink.
- Lay out for the box, never scale a square into FULL; first FULL use adds a `⇕` tall layout (`components/README.md`).
- A typing question card starts after the kicker's words, and the kicker lands on the first spoken word (`kickerAt`).
- Dark HEAD punch: me full frame, dimmed (`brightness(0.38) saturate(0.6)`), graphic above my head (y ≈ 96–500).
- Whisper can put short words up to 1 s early in a pause: pin from the envelope (`pins`) and recheck trailer segments starting there.
- Small UI slots take the official mark, not the wordmark; wide wordmarks get a wide box (`logoW`), never a square.
- SVG `width`/`height` that don't match its `viewBox` aspect: size the tile to the declared aspect; don't edit the attributes.
- SVG logo with no `viewBox` crops when resized: render it to PNG and use that.
- Three oversized intro lane headers overlap in one card: move them, keep size.
- Hyphenated and possessive words are one token: write cue phrases as spoken.
- Fade a clipped scrolling list's top edge with a CSS mask, or half-chips show.
- Never spread `opacity: undefined` into a sprung component: wrap extra opacity or filter in a div.
- A cue is scoped to its beat; a phrase repeated inside the beat needs a longer phrase or `from`.
- Composition ids: a-z, A-Z, 0-9, `-` only; an underscore fails the whole batch.
- Word data holds digits for number words (`resolve_cues.py` maps them); anchor list numbers with the next word.
- `PipelineCanvas` stations are transparent: draw connectors edge-to-edge in the gaps.
- Positioning `transform` on an outer div, `enter()`/`popIn()` on an inner one, or it's overwritten.
- Bring each scene's base layout in on its first word, details later; overlap card scenes 2 frames, not 10.
- Verify against CTC the first word of any sentence that triggers a dark punch or state switch.
- Stamps are opaque: ≤ 60% of the object's width, lower half.
- Anchor step badges on a short code line and highlight the long one.
- An element dropping into a panel renders after that panel in JSX, or the panel hides it.
- Unspoken code: put it under the preceding diagram; light lines as they're named.
- If a to-scale bar hides the point, show a labelled zoom, never fake proportions; check on-screen arithmetic.
- A dark FULL scene waiting on a late number: show the counter at zero from its first frame.
- Under the end card, `<Freeze>` the frame at `srcOut − 1` and dim it; never play past it.
- Set `fontVariantLigatures: 'none'` on every code and terminal span (done in `CodeCard`).
- Key a dark punch that starts on a cut to the segment boundary (`TL.segments[i].from`).
- Rewinds clip drawn content, not labels; world pieces slide out, never fade.
- A card scene replacing a SPLIT world stays transparent below the card (also `Transit`'s `background`), or it hides my face.
- Brand-specific pieces branch on theme `BRAND` (the twin shares the code).
- After the hook, no frame numbers: cue-relative only (twin).
- Head layer: `src/lib/HeadVideo.tsx` plays the cut at `timeline.json`'s `k`; wrap it, never rewrite. `edl_picture.json` is in 1x frames.
