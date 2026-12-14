# Standing rules

Per-video code lives in `projects/<name>/work/`, never in the toolkit. Every video first checks the git-tracked `icons/` and `components/` (specs, approved Remotion code).

## House numbers
The only copy of these values; other files point here.
- **Reel length:** a reel is any video with final length ≤ 2:59 (or the prompt's limit). No shorter target, no "cut to one idea".
- **Length:** final incl. end card under 2:59: cut to the script, then speed-up to 1.3x, then cut lines until it fits (`pipeline/take-selection.md`).
- **Opener:** hook first: text hook at frame 0 (`pipeline/hook.md`), spoken hook within 3 s. Series: then the spoken **series tag** ("This is AI System Design, number seven.") + a `<Series> · #N` badge. One-offs skip it. **No greeting.** Legacy: a recorded "Namoshkar!" stays after the hook (or tag), never cut.
- **Pauses:** 0.2–0.3 s; `//` beats 0.4–0.5 s.
- **Close:** one-line recap, then "Bye bye, sayonara!" with a wave.
- **Pace:** ~160 wpm. Max spoken words = 160 × minutes, minus room for clips (3 min ≈ 430–450). Over is fine: Length fits it.
- **Loudness:** every deliverable is −16 ± 0.5 LUFS integrated, true peak ≤ −1.5 dBTP.
- **Music:** instrumental only; 20 dB under my voice (fail < 15 dB), 1.5 s fade-in, ducking holds 0.3 s pauses (`pipeline/music.md`).

## Icons
- Before downloading any icon or logo, `grep -i '<brand>' icons/icons.md`; reuse `icons/<File>` if listed. Else download the **official** version into `icons/logos/` (generic UI: `icons/ui/`) and add a row (source URL, license, date). Never Read the table whole (a hook blocks it; to edit it or `components/index-full.md`, Read ≤ 40 lines).
- Never save icons inside project folders (no `assets/logos/`, no `SOURCES.md`). Add each video that uses an icon to its "Used in".
- Remotion reads them via the `public/icons` symlink: `staticFile('icons/logos/<file>')`.

## Components
- Read `brand.md` + only the active `brands/brand-N.md`, then `components/index.md` (✓ = saved code), single rows with `grep -i '^| \[<Name>\]' components/index-full.md` (never Read it whole; never bulk-read `components/`), and only the specs (`components/specs/<Name>.md`) the scene table needs.
- ✓ components: import `shared/<Name>/<Name>` and set props; fit a variation with a new prop (old props keep working). New code only when nothing fits, spec first, inside `work/`. The library is the default, not a limit.
- After the final render, save every new or extended component that worked, same commit (`components/code/README.md`, Library rules).

## GPU
- GPU work runs via `gpu-run`, verified first. Renders and encodes never move to the CPU; same-output jobs may, never silently (`pipeline/gpu.md`).

## Model routing
- **Sonnet** by default. **Opus** only at creative checkpoints and visual QA, via the `creative-director` and `vision-qa` subagents; **Haiku** only as the boilerplate chain's last resort (`pipeline/model-routing.md`).
- Deterministic checks first (`tools/validate/vt_validate.py`, ffprobe, reports on disk). Never spend Opus on what a script can verify.

## Delegation
- `pipeline/delegation.md`. Run single commands yourself; only multi-file boilerplate from a final spec goes to the chain Copilot → Codex → cursor-agent → Haiku (check usage first, verify and log results).
- **Never delegate:** script, cuts, storyboard, creative take, layout states, sound map, `brand.md`, final component visuals, render settings, QA, anything on screen that hasn't been reviewed.
- Heavy jobs: `pipeline/delegation.md` §5.
- Pipeline scripts live in `tools/` and read `work/config/`; never copy or rewrite one in a project.
- Send independent tool calls (reads, probes, greps) together in one turn; fewer turns = fewer tokens.

## Inspecting a video
- Any request to check, review, QA or "look at" a video, frames, captions or cuts: follow `pipeline/video-inspect.md`. Run video-inspect first, never dump frames as images, and let `vision-qa` judge them.

## Creative direction
- My script's visual cues say **what the viewer must understand**. They are the baseline, not a limit: bring your own take where it explains better or holds attention (`pipeline/composition.md`).
- **You may change:** how a cue is visualised, animation style, reveal order within a beat, the layout state of a beat (HEAD / FULL / SPLIT, `brand.md`) and its switch points (within a beat or two), extra graphics, emphasis, SFX, zooms.
- **You may NOT change:** spoken lines (never reword; cut only at Length's last step), the facts or code shown, `brand.md`, the length limit, or the intent of a cue (what the viewer must understand).
- **Priority order:** `brand.md` → hard rules (length step order, never modify raw footage) → intent of my script cues → your creative take → skill defaults.

## Skills
- `CLAUDE.md` and `brand.md` win over any tool's or skill's defaults: colors, fonts, caption style, pacing, motion. Skills decide how a step is done, never the look or feel. See `SKILLS.md`.
- stickman-video: use only its engine (engine/ → src/stickman/) for single stick-figure beats inside /reel or /coding-video. Never run its video workflow. Colours from theme.ts.

## OpenAI
- Transcribe with local Whisper on the GPU. Never use the paid transcription API.
- If an OpenAI model is truly needed, pick a smaller, cheaper model, never the flagship, and tell me which one and why.
- Load keys from `.env`. Never print, log or copy them.

## Voice cleanup
- **Before any Whisper/ASR on talking-head audio, pass the gate in `pipeline/voice-cleaning.md`. No exception without my approval. In autopilot, no reply from me IS approval (that file → Approval).**

## Installs
- CLIs and models: global or user-wide (apt, `npm i -g`, pipx, one shared user venv; models in `~/.cache`).
- Libraries (Remotion, simple-icons): per project, in `work/`. Playwright + Chromium: global (`/setup`).

## Web captures
- Take web screenshots and screen clips yourself with Playwright (`pipeline/web-capture.md`); I supply only private or login-only ones, in `assets/`. Never alter a page's content.

## Workflow
- Never modify `raw/` or `assets/`. Work on copies in `work/`.
- For each paragraph, keep my LAST complete, clean take. Captions follow my actual words, not the script.
- Series episodes live in `projects/<playlist>/<NN>-<topic>/` and also obey `series/<playlist>.md`.
- One session per stage: Prep, Cut, Compose, Deliver (`pipeline/stages.md`). Start from the session brief, never the whole log (`log.md` wins on conflict); end with a handoff in it. `/compact` only as a fallback.
- Rough cut: script match passes → go on, else wait for my OK (autopilot: 3 min, then auto-OK) (`pipeline/take-selection.md`).
- Autopilot: `tools/autopilot.py` (`pipeline/autopilot.md`); gates and failures wait ≤ 3 min, then auto-OK / waived (my `2`, comment, stops the timer); only I stop it; self-repairs (Sonnet, max 2 per failure).
- Logs go to `work/logs/`, never into the chat. Report a summary.
- Every project turn gets a `log.md` entry (`pipeline/project-log.md`): hooks write prompt, header, time, tokens; you write only **Changes / Decisions / Not done / Handoff**. Append only.
- A rule must read only one way. Out of room: move detail to a new `.md` and point to it; never squeeze the wording.
- Lessons from a video update the toolkit too: a one-line rule (≤ 200 chars) in the pipeline file's Gotchas, merged with duplicates; the story in `docs/lessons.md`.

## Quality bar
- Hide every jump cut: alternate 100% / ~108% framing, or cover the cut with a screen or graphic.
- One light grade for the whole video: fix white balance, lift shadows, add a little contrast, keep skin natural.
- Motion is spring or ease-in-out only, never linear. Stagger by 4–6 frames. Everything has an exit.
- Acts, camera, motion tests: `pipeline/motion.md`.
- 5% safe margins on one grid, and one radius, shadow and border everywhere (`brand.md`).
- Scenes get rects from `layout/` (column, Stack, Grid); never hand-written x/y for cards.
- Visuals trigger on the word timestamps of what I say, never on fixed times.
- No screenshot stays static for more than 3 s. No dead air. Use J/L cuts where they smooth the flow.
- Never cover my face. Never stretch me. No text cut off. Captions are always readable.
- Every visible hit that should sound gets one SFX from the kit (`pipeline/sound.md`).
- Deliver at House numbers loudness with A/V sync verified at the start, middle and end.

## Deliverables
- **Reels (see House numbers) are 9:16 only:** the main video (1080x1920), an SRT, a trailer + SRT **only if the prompt asks** (`pipeline/trailer.md`), a 1080x1920 cover/thumbnail in `out/thumbnail/` plus the ChatGPT kit (`pipeline/thumbnail.md`), `<name>_social.json` (`pipeline/social-copy.md`), and the carousel twin **only if the prompt asks** (`pipeline/carousel.md`). No 16:9 renders, stills or QA for a reel. Don't wait to be asked.
- Long-form (> 3:00): the 16:9 + 9:16 set in `/coding-video`.
- Hindi twins (`/hindi-twin`) ship only video, SRT, trailer + SRT if English has one (+ new-brand covers).
- X Premium: **yes**.
- Final files go in `projects/<name>/out/`; intermediates stay in `work/`.
