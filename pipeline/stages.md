# Stages

**Goal:** one Claude session per stage, not one per video. `tools/autopilot.py` can run every stage unattended (a stage run follows `pipeline/autopilot-stage.md`; driver: `pipeline/autopilot.md`): under it, each stage ends with the status line named in its row. Context (and images) piles up over a whole video, and a 400K-token session re-reads all of it on every turn. Each stage starts clean and picks up from `log.md`. `context_guard.py` warns at 200k context and calls the handoff at 300k (autopilot runs: 160k and 200k, then `CONTINUE`; `config/context.json`): do as it says.

| Stage | Steps (`/coding-video` numbering) | Ends with (autopilot status) |
|---|---|---|
| 1 · Prep | Inspect/probe originals, identify talking-head recordings, mandatory voice-cleaning gate, then transcribe; `tools/capture_sources.mjs` on the script's `## Sources` (`pipeline/web-capture.md`) runs in the `net` lane beside cleaning and Whisper; a Hindi recording in `raw/` joins the same batches after the English (1–9) | handoff (`STAGE_DONE`) |
| 2 · Cut | take selection, rough cut (10–11); music pick, and the audition if asked (`pipeline/music.md`) | handoff + **rough-cut gate**: `tools/qa/script_match.py` passes → approved and go on; fails → wait for my OK (`GATE rough_cut`; autopilot: auto-OK after 3 min) |
| 3 · Compose | storyboard with Creative take (9:16: hook beat first, `pipeline/hook.md`) → **my approval** (`pipeline/composition.md`, Storyboard first; autopilot: `GATE storyboard`, no auto-OK) → composition, sound (`pipeline/sound.md`: sound map, cues, offline mix with the music bed), scripted layout QA then `vision-qa` on the beat stills (`pipeline/fill-check.md`), 3 motion tests (`pipeline/motion.md`: scripted layout QA, `GATE motion`, auto-OK after 3 min), render (12–13): write the final render batch, **then** the handoff (naming the batch and its `work/jobs/` folder), launch it in the background (autopilot: yield it) and end the stage without waiting | handoff (`WAIT_BATCH <render batch> --then-next`) |
| 4 · Deliver | first, while the render runs: SRTs from the timeline, thumbnail plan and covers (Remotion stills on `--gl=swangle` while the GPU is busy), social copy, the carousel plan if asked; then, on the final file: subtitles check, trailer if asked (reels ≤ 2:59: 9:16 only, no 16:9 render, QA or stills; long-form: 16:9 + 9:16), QA with the voice-over-music checks, mute test, scripted layout QA on the final's stills (`pipeline/fill-check.md`) and video-inspect, `tools/music/finalize.py` (`pipeline/music.md`), carousel stills if asked (`pipeline/carousel.md`, no stops), **save components** to `components/code/` (`CLAUDE.md`, Components), report (14–20). Every job that needs the final (cutout, covers, mute test, QA, A/V sync, voice over music) goes in **one** laned batch (`after=`); small fixes after QA (a cover still, an SRT) run in the session, not as a new batch (`pipeline/thumbnail.md`, Fix rounds) | handoff + final report (`STAGE_DONE`) |

In Compose, be a creative co-director: script cues are the baseline, not a limit; improve them within the rules in `CLAUDE.md` (Creative direction), and list every creative change in `log.md`.

`/reel` uses the same stages and numbering. `/clipify` candidate picking is part of stage 2, but its dialogue-mode source transcript is also gated by `pipeline/voice-cleaning.md`. `/clipify` action mode does not use Whisper.

## Stage 1 · Prep execution order

**`vt-python tools/prep.py projects/<name>` runs Prep without Claude** on a normal run (autopilot runs it first): `script.md` from a template-form editing prompt, inventory, preflight, both batches, every report check of the voice gate, voice-store, handoff table, `log.md` entry. Exit 0 = Prep done. Exit 10 (`NEEDS_CLAUDE`: free-form prompt or prose Sources, unclear recordings) or 1 (a real failure): Claude's Prep session continues from its output, keeping what it finished.

**Before any Whisper/ASR on talking-head audio, pass the gate in `pipeline/voice-cleaning.md`. No exceptions without my approval (that file → Approval).** The gate file holds the full Prep order (probe → inventory → preflight → clean → report checks → listening → Whisper → transcript review → per-recording handoff table) and the failure handling.

## Delegation

**Delegation in every stage** (`pipeline/delegation.md`): Claude runs single commands directly; only multi-file boilerplate from a final spec goes to the CLI chain; heavy jobs (voice cleaning, renders, Whisper, final encodes, video-inspect, installs) run through `tools/jobs/batch.sh` as a background command, one batch per stage step (lanes run independent jobs side by side, `pipeline/delegation.md` §5), read when it ends with one `job_report.py` table (no polling, no runner subagent). If Compose's render batch is still running, Deliver does the render-independent work first and reads its table when notified. Creative and QA work stays with Claude; the sound map is yours.

## Starting a stage

- **Use the session brief.** The `SessionStart` hook (`tools/hooks/session_brief.py`) prints the current project's state, approvals, open issues and latest `### Handoff`. If it names this stage's project, don't re-run `project_state.py show` or re-read the handoff; read more of `log.md` only where the brief says it was truncated.
- **No brief, or it names another project:** run `vt-python tools/project_state.py show projects/<name>`, then read only the latest `### Handoff` block and open issues in `log.md` (`grep -n '### Handoff' log.md`, read from the last match), never the whole file.
- Set the stage, so this stage's turns are counted under it: `vt-python tools/project_state.py set-stage projects/<name> <prep|cut|compose|deliver>`.
- **A continuation** (after a batch, a gate or a context handoff) reads the handoff's `Next step reads:` files plus `brand.md`, not all of the stage's docs; others only if a step needs them. A first run of a stage reads all of its docs.
- Then read the project files the stage depends on (`script.md`, `work/cutlist.md`, the EDL, `timeline.json`… as relevant), `brand.md` and this stage's `pipeline/` files. `CLAUDE.md` is already loaded; never Read it again.
- If the previous handoff has an unresolved open issue that blocks this stage, fix it if you can; otherwise it is a `FAIL` (autopilot) or a question for me.
- Stage 3 never starts without the rough-cut approval in `log.md` as `**Approval:** rough_cut=approved` (auto-approved by the script match, or my OK; mirrored in `project-state.json` after `vt-python tools/project_state.py sync-handoff projects/<name>`).

## Ending a stage

- Write a handoff entry to `log.md` (format in `pipeline/project-log.md`): decisions and the reasons for them, rejected options, open issues, files produced, and next steps. Update `project-state.json` (`vt-python tools/project_state.py sync-handoff projects/<name>`) and optional `work/context/<stage>-context.md` (`pipeline/context-handoffs.md`).
- Write it so a fresh session with no memory of this one can continue without re-deriving anything: name exact files, timestamps, and parameter values.
- After the Deliver stage's fresh final QA: `vt-python tools/project_state.py record-final-qa projects/<name> pass|fail`.
- Record the stage: `vt-python tools/vt_log.py record projects/<name> --stage <stage>` writes `work/metrics/<stage>-<run_id>.json` (usage is filled in once this turn's footer exists). Add `--validators pass|fail` and `--final-qa pass|fail` only for checks you ran. The Stop hook doesn't do this (`docs/optimization/benchmark-protocol.md`).
- Then tell me the stage is done and to start the next one in a new session (`/clear`, then the next stage's prompt). Under autopilot, print the status line instead.

## Fallback

`/compact` only when a single stage genuinely outgrows a session (e.g. a long debugging run in stage 3). Write a handoff to `log.md` before compacting, so nothing is lost if the summary drops it.
