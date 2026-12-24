---
name: reel
description: 9:16 reel pipeline (1080x1920) for any video whose final length is ≤ 2:59. Hook first (no greeting), with big captions and fast pace.
argument-hint: <name>
---

# Reel (9:16, 1080x1920, 30 fps)

**Length, pace, opener, close and loudness: `CLAUDE.md` → House numbers.** Read only what the current stage needs (`pipeline/stages.md`).

**Stage 1 · Prep:** probe the footage (`pipeline/probe-and-trim.md`), then **Before any Whisper/ASR on talking-head audio, pass the gate in `pipeline/voice-cleaning.md`. No exceptions without my approval (that file → Approval).** It has the exact `clean_audio.py` command. Then Whisper on the verified WAVs (`pipeline/transcribe.md`) and the per-recording handoff table; `/clipify`, `/cut-video` and `/add-zooms` reuse those WAVs.

## Brief rules (fixed for every video)

Prompts follow `templates/editing-prompt.md`. These rules apply without being repeated there; the prompt's notes win where more specific. `CLAUDE.md` (Quality bar, Creative direction) applies in full: it should feel like a premium explainer, not a slideshow.

- **Default world:** chosen per topic from the mapping table in `pipeline/visual-grammar.md`; the series file's line and the prompt's `**Spine world:**` win.
- **Footage and layout.** Talking head is portrait phone video unless the prompt says otherwise. Every beat is HEAD, FULL or SPLIT (`brand.md` Layout, `components/specs/layout-states.md`); no default, mix all three. FULL: about 3–4 strong moments, each a world or a tall layout with anchor / mechanism / payoff (`pipeline/visual-grammar.md`, FULL beats); one card-sized graphic goes SPLIT. The script's `[B07 | mm:ss–mm:ss | STATE]` tags are the plan; switch points may move by a beat or two. HEAD uses the portrait recording natively; keep the face out of the top ~12% and bottom ~20%. Switch by hard cut or brand wipe only where a concept starts or ends.
- **Script into the project.** The prompt's `# Script` → `projects/<name>/script.md` in the style of `templates/script-reel.md`, with a Glossary and beat IDs (add `B01…` if the prompt's script has none). A `# Hindi script` section is only saved, with `tools/twin/save_hindi_script.py`; do nothing else with it. Keep a `Hindi brand:` line in `script.md`.
- **Caption prep (Prep).** In the `script.md` Glossary: caption spellings and number formatting (digits, ₹, %, separators). Generate captions from the cut transcript. Follow `pipeline/subtitles.md` for script CAPS and QA.
- **Teleprompter (Prep).** `vt-python tools/teleprompter.py projects/<name>` writes `work/teleprompter.txt` (+ `_hi` with a Hindi script); run it as soon as `script.md` is saved and report its warnings. Strip delivery marks from captions.
- **Sources (Prep).** Save the prompt's `## Sources` into `script.md` (cues cite `[S2]`) and capture them with `tools/capture_sources.mjs` (`pipeline/web-capture.md`, mobile viewport). Search only for a source marked `find the source`.
- **Never cut a script line before the speed cap**; never the hook, series tag, a recorded greeting (legacy), recap or sign-off.
- **HARD RULE: length (final + end card under 2:59, or the prompt's limit).** In this order, stop at the first step that fits:
  1. Cut retakes: keep the last complete, clean take of each paragraph (`/cut-video`, `pipeline/take-selection.md`).
  2. Tighten pauses and hold each `//` beat (House numbers; `build_cfg.py` places them from `script.md`); remove fillers and restarts; keep the deliberate pauses (`//` beats) and the pause before the sign-off.
  3. Pace speed-up `k` from `tools/cut/pace.py` (floor 160 wpm, then length with the end card, never above the prompt's cap, default 1.3x), sync-safe (`pipeline/take-selection.md`, Length).
  4. Still over at the cap: cut whole lines, fewest first, until it fits, without stopping; flag each (`pipeline/take-selection.md`).
- **Opener and hook.** House numbers; the first 4 s: `pipeline/hook.md` (storyboard, stills, captions, Mute test). Hook style: `/scriptwriting`. A series episode shows `SeriesTag` while the tag is spoken. If the strongest line is mid-recording, move it to the very start.
- **Progress mascot.** `ProgressMascot` is on by default (`components/specs/ProgressMascot.md`); `**Mascot:** off` in the prompt or `script.md` → `REMOTION_MASCOT=off`.
- **Fast pace.** The visual changes every 1.5–3 s. No beat holds still.
- **Captions.** `components/specs/Captions.md` (reel mode): 1–3 words, ~80 px, placed per state. Text stays clear of the right ~15% and bottom ~20%.
- **Ending.** The House numbers close (the recap pays off the hook); an `EndCard` ≤ 2 s may follow.
- **Playlists.** Also follow `series/<playlist>.md`.
- **Skills.** Cut with `/cut-video` (`aggressive`; House numbers pauses win); punch with `/add-zooms` (punches and ratchets only). For a long source, ask me to run `/clipify` (I start it; dialogue mode) for 3–5 candidates, show them, then build each chosen one.

- **Music.** `pipeline/music.md`: pick (and audition) at the end of Cut, mix in Compose, voice checks and `finalize.py` in Deliver. Never choose a track yourself.

## Checkpoints
1. One session per stage: Prep · Cut (take selection + rough cut; report length and speed-up; **rough-cut gate**, `pipeline/take-selection.md`) · Compose (ends once the final render batch is launched) · Deliver.
2. Storyboard by the `creative-director` subagent (`pipeline/composition.md`): spine world and acts, 2–3 options per key beat, a beat table and the "Creative take" list. **I approve its Review section before anything is built** (`pipeline/composition.md`; no auto-OK). Then **3 motion tests** (the prompt's beats, else the hook and the two strongest world/camera beats; `pipeline/motion.md`): the director reviews their motion strips, then I watch the clips (**motion gate**: autopilot auto-OKs after 3 min, `pipeline/motion.md`); bigger changes go in the summary.
3. Build scene by scene, render through `gpu-run`, then the fill check (`pipeline/fill-check.md`), video-inspect (`--thorough` on the final) and QA (`pipeline/qa.md`), with a motion strip across every transition.
4. Deliver, **9:16 only** (never build, still, QA or render 16:9). While the render runs: SRTs, cover plan + covers (`--gl=swangle`), social copy, carousel plan if asked; then QA, mute test, video-inspect, carousel stills if asked (`pipeline/stages.md`):
   - `out/<name>_9x16.mp4` + SRT at House numbers loudness.
   - Trailer **only if the prompt asks**: `out/<name>_trailer_9x16.mp4` + SRT, the prompt's `## 60-second cut` if given, else the default 15–20 s one (`pipeline/trailer.md`).
   - Cover 1080x1920 + ChatGPT kit (`pipeline/thumbnail.md`).
   - `out/<name>_social.json` (`pipeline/social-copy.md`; no YouTube chapters: `shorts_title` and a short description).
   - Carousel twin **only if the prompt asks**: `/carousel <name>` (no stops); stills after final QA.
5. Save components (`components/code/README.md`, Library rules), update "Used in" in `icons/icons.md`, apply any series-file update the prompt asks for.
6. Project log every turn (`pipeline/project-log.md`).
