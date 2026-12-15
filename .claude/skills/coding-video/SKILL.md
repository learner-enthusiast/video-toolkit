---
name: coding-video
description: Long-form (> 3:00) 16:9 coding video pipeline (tutorial or project demo) from raw talking-head and screen footage to a delivered MP4 with SRT. A coding video of ≤ 2:59 is a reel: 9:16 only.
argument-hint: <name>
---

# Coding video (16:9, 1920x1080, 30 fps; long-form > 3:00)

**Opener, close, pace and loudness: `CLAUDE.md` → House numbers.** Read only what the current stage needs (`pipeline/stages.md`).

**≤ 2:59 is a reel: 9:16 only.** Follow these stages, but frame, lay out, render, QA and thumbnail per `/reel` (hook: `pipeline/hook.md`): no 16:9 output or `PresenterSplit`. The 16:9 steps below are long-form only.

## Brief rules (fixed for every video)

Prompts follow `templates/editing-prompt.md`. These rules apply without being repeated there; the prompt's notes win where more specific. `CLAUDE.md` (Quality bar, Creative direction) applies in full: it should feel like a premium explainer, not a slideshow.

- **Default world:** CodeMorph (spine). A ≤ 2:59 video or a topic that is mostly architecture picks from `pipeline/visual-grammar.md`; the prompt's `**Spine world:**` wins.
- **Footage and layout.** Talking head is portrait phone video unless the prompt says otherwise. Every beat is HEAD, FULL or SPLIT (`brand.md` Layout, `components/specs/layout-states.md`); no default, mix all three. A FULL beat is a world or a box-laid-out scene with anchor / mechanism / payoff (`pipeline/visual-grammar.md`, FULL beats). The script's `[B07 | mm:ss–mm:ss | STATE]` tags are the plan; switch points may move by a beat or two.
- **Script into the project.** The prompt's `# Script` → `projects/<name>/script.md` in the style of `templates/script-tutorial.md` or `templates/script-project-demo.md` (≤ 2:59: `templates/script-reel.md`), with a Glossary and beat IDs (add `B01…` if the prompt's script has none). A `# Hindi script` section is only saved, with `tools/twin/save_hindi_script.py`; do nothing else with it.
- **Caption prep (Prep).** In the `script.md` Glossary: caption spellings, number formatting (digits, ₹, %, separators) and orange-highlight words, from the prompt's notes, else derived from the script and listed in the handoff. Captions follow my actual words.
- **Teleprompter (Prep).** `vt-python tools/teleprompter.py projects/<name>` writes `work/teleprompter.txt` (+ `_hi` with a Hindi script); run it as soon as `script.md` is saved and report its warnings. Marks never reach captions; `**power words**` are highlighted.
- **Sources (Prep).** Save the prompt's `## Sources` into `script.md` (cues cite `[S2]`) and capture them with `tools/capture_sources.mjs` (`pipeline/web-capture.md`; `--viewport desktop` for long-form). Search only for a source marked `find the source`.
- **Never cut a script line before the speed cap**; never the hook, series tag, a recorded greeting (legacy), recap or sign-off.
- **HARD RULE: length (final + end card under 2:59, or the prompt's limit).** In this order, stop at the first step that fits:
  1. Cut retakes: keep the last complete, clean take of each paragraph (`/cut-video`, `pipeline/take-selection.md`).
  2. Tighten pauses and hold each `//` beat (House numbers; `build_cfg.py` places them from `script.md`); remove fillers and restarts; keep the deliberate pauses (`//` beats) and the pause before the sign-off.
  3. Pace speed-up `k` from `tools/cut/pace.py` (floor 160 wpm, then length with the end card, never above the prompt's cap, default 1.3x), sync-safe (`pipeline/take-selection.md`, Length).
  4. Still over at the cap: cut whole lines, fewest first, until it fits, without stopping; flag each (`pipeline/take-selection.md`).

**Stage 1 · Prep** (steps 1–9). Probe every original source (`pipeline/probe-and-trim.md`; never modify `raw/` or `assets/`), then **Before any Whisper/ASR on talking-head audio, pass the gate in `pipeline/voice-cleaning.md`. No exceptions without my approval (that file → Approval).** It defines steps 2–9, through Whisper (`pipeline/transcribe.md`) and the handoff table. No cut selection with an unverified voice recording.

**Stage 2 · Cut**

10. **Take selection:** `pipeline/take-selection.md` with `/cut-video` (`balanced`; House numbers pauses and keep-last-take win). Write `work/cutlist.md`.
11. **CHECKPOINT:** 720p rough cut (talking head + verified audio) to `out/roughcut_preview.mp4`, with the cutlist summary, weak or missing lines, and the music pick or audition previews (`pipeline/music.md`). Write the handoff, then the **rough-cut gate** (`pipeline/take-selection.md`).

**Stage 3 · Compose** (only after `rough_cut=approved` is in `log.md`)

12. **Composition:** `pipeline/composition.md`. Storyboard by the `creative-director` subagent: spine world and acts, 2–3 options per key beat, a table (`beat · length · state · layers · world · camera / primary motion · transition in · components inside the world · evidence · ref card`), plus the "Creative take" list. Then **3 motion tests** (the prompt's beats, else the hook and the two strongest world/camera beats): the director reviews their motion strips, then I watch the clips (**motion gate**: autopilot auto-OKs after 3 min, `pipeline/motion.md`); bigger changes go in the summary.
13. **Render:** `pipeline/render.md`. Launch the batch, then write the handoff and end the stage.

**Stage 4 · Deliver** (render-independent work first, while the render runs: SRTs, thumbnail plan and covers on `--gl=swangle`, social copy, carousel plan if asked; then QA and everything on the final file, `pipeline/stages.md`)

14. **Subtitles:** `pipeline/subtitles.md`.
15. **Trailer (only if the prompt asks):** `pipeline/trailer.md`. The prompt's `## 60-second cut` if given, else the default.
16. **QA:** `pipeline/qa.md` on the main video and the trailer if there is one; `vision-qa` looks at every sheet and the motion strips. Run the fill check on the 9:16 outputs (`pipeline/fill-check.md`). Fix failures before reporting.
17. **Thumbnail:** `pipeline/thumbnail.md`. Always.
18. **Social copy:** `pipeline/social-copy.md` → `out/<name>_social.json`. A ≤ 2:59 video also gets `/carousel`, only if the prompt asks.
19. **Save components:** `components/code/README.md`, Library rules; update "Used in" in `icons/icons.md`; with music, the checks and `finalize.py` in `pipeline/music.md`.
20. **Report:** files in `out/`, durations, loudness, choices, lines worth re-recording, anything not done. Fold lessons into the toolkit.

## Deliverables (long-form)
- Long-form (> 3:00) keeps 16:9 + 9:16 as before: every long-form video ships with the main video and its SRT, a trailer only if the prompt asks (landscape 16:9 + portrait 9:16, an SRT each, `pipeline/trailer.md`), thumbnails in `out/thumbnail/` along with a ChatGPT kit (up to 3 static assets plus a ready prompt and a template for my own) (`pipeline/thumbnail.md`), and `<name>_social.json` with ready-to-paste titles, posts and hashtags for LinkedIn, X, Instagram, Facebook, Threads and YouTube (`pipeline/social-copy.md`). Don't wait to be asked.

Project log every turn (`pipeline/project-log.md`).
