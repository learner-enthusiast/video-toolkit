# Autopilot

**Goal:** one command runs a whole edit (Prep → Cut → Compose → Deliver, then the Hindi twin's H1 and H2 when a Hindi recording exists) while I'm away. Every gate auto-approves after 3 minutes without a reply; only real errors stop it. This file is the only place that explains the driver, the status contract, the gates and the reply file.

## Run it
`tools/autopilot.py projects/<name> [--prompt projects/<name>/editing-prompt.md] [--dry-run] [--detach]` from the toolkit root. `--detach` runs it in its own session (survives closing the terminal or the Claude session; output in `work/autopilot/driver.out`); a second driver for the same project is refused.
- The driver is plain Python (0 tokens). It wraps itself in `systemd-inhibit --what=sleep:idle`, reads `project-state.json`, and runs each stage as a fresh headless session: `claude -p "<stage prompt>" --model <config/model-routing.json → autopilot.stages> --output-format stream-json --verbose --permission-mode acceptEdits`, with the allow/deny lists in `.claude/settings.json` (never a full permission skip). The first stage's prompt also carries the editing prompt.
- Before each stage run it sets `project-state.json`'s stage (twin: H1 `cut`, H2 `deliver`) so the log hook books tokens right.
- **Resume:** run the same command again. Its state lives under `autopilot` in the English `project-state.json` (stages done, batches with their file hash and exit code, the pending step, auto-decisions); a finished stage or batch never runs twice.
- **Usage limits:** any limit message ("You've hit your 5-hour limit · resets 1:50am", weekly, usage) on a stage or repair run is never a failure: the driver logs it, sends a notification, sleeps until the printed reset (a reset that just passed: retries in 3 min; none printed: every 30 min) and resumes the same step, every time.
- **Setup:** `raw/` + `log.md` is enough: the driver adds missing `/new-video` pieces (never overwrites) and, with no `editing-prompt.md`, saves the newest `work/prompts/` prompt that names the project (≥ 400 chars, unwrapped) as it.
- `--dry-run` prints the plan from the current state and runs nothing.
- **Live progress** (0 tokens: the driver reads the stream): one line per tool call (`21:34 · Compose · Bash: render beat stills`), one per batch job start and end (id, lane, seconds, from `work/jobs/*.status`), `=== 3 · Compose started 21:20 ===` / `=== done in 42 min ===` around each stage, and after 60 s of silence `still running · 14 min · last: <action>`. The final status comes from the stream's `result` event.
- Repairs print `🔧 repair 1/2 · Compose · motion.batch`, their tool lines with `🔧`, then `🔧 repaired · <cause → fix>` or `🔧 gave up · <why>`.
- `--status` (another tab, read-only): stage, minutes, last 10 actions, running batch jobs, GPU, any waiting gate, repairs so far; reads `work/autopilot/live.json` and `log.txt`.
- **Files** (`work/autopilot/` of the English project): `log.txt` (one line per step: time, stage, status, seconds, tokens; plus the progress lines), `live.json` (what `--status` reads), `summary.md` (Repairs first, then flagged beats, every auto-decision and flag, for me to review), `reply.txt` (my reply), `script_match.json`.

## Status contract (every stage)
A stage under autopilot ends its last message with exactly one status line:

| Status | Meaning | Driver does |
|---|---|---|
| `STAGE_DONE` | stage finished, handoff written | moves on |
| `WAIT_BATCH <batch file>` | heavy work queued | runs `tools/jobs/batch.sh` itself, then starts a fresh continuation run from the short handoff the stage wrote before yielding, plus the `job_report.py` table |
| `WAIT_BATCH <batch file> --then-next` | the handoff is written and the stage is done; only the batch remains (Compose's final render) | starts the batch in the background and moves to the next stage, which does the render-independent work first and then yields `WAIT_BATCH <same file>` |
| `GATE rough_cut <cut transcript> <rough cut video>` · `GATE motion <clips>` | needs approval | runs the gate (below) |
| `CONTINUE` | context handoff mid-stage (`context_guard.py`) | fresh continuation run; 3 in a row without progress (no file changed in the project but `log.md`, state, `work/autopilot|logs|prompts|metrics|context`) is a `FAIL` |
| `FAIL <reason>` | real error | notifies and stops; I fix it and re-run the same command |

- Before yielding `WAIT_BATCH` or `GATE`, write a short `### Handoff` in `log.md` (what is done, what the continuation does next), so the fresh run can pick up.
- Never wait on a batch inside a session (no background launch, no polling): yield `WAIT_BATCH`. A batch that fails twice is a `FAIL`.
- **Never ask.** Decide, log it in `log.md` and add one line to `work/autopilot/flags.md` (`- <stage> · <what> · <why>`); `- ! <beat> · …` puts it at the top of the summary.
- Writes under `projects/**/raw/` are refused by `tools/hooks/read_guard.py` (a deny rule naming `raw` would also block `ffprobe` on it).
- `FAIL` is only for real errors: the GPU check fails, a batch fails twice, the voice-cleaning gate fails on the recording itself (`FAIL voice-gate <reason>`: never repaired), a missing input, a tool refusing (`tools/twin/gate.py`, an unknown romanization).

## Gates (3 minutes, then auto-OK)
The driver notifies me with `notify-send` and a terminal bell and prints the file paths. I reply by typing in its terminal or by writing `work/autopilot/reply.txt`: `ok` approves; anything else is a change note for a fresh fix run of that stage, which re-renders and yields the gate again. No reply in 3 minutes (`GATE_WAIT`) is OK.
- **Rough cut** (end of Cut; twin H1 too): `vt-python tools/qa/script_match.py <script.md> <cut transcript> --media <rough cut>` compares the cut's transcript with the script's spoken lines (normalised, fuzzy). It auto-approves only if the overall match ≥ 0.90, **every** script line ≥ 0.80, the length is under 2:59 and no retake is flagged. Then `rough_cut=approved (auto-approved (match 0.94))` goes into `log.md` through `project_state.py record-approval --note`. A failed check is named in the notification; a timeout records `(auto-approved (timeout; <match line>))` with a `!` flag. Twin: give the romanized cut transcript (`hindi_captions.py --romanize-only`); the driver adds `--romanized` (spellings folded on both sides, `lokal` = `local`; same thresholds). Hindi number words count as numbers everywhere (`gyara` = eleven).
- **Motion tests** (Compose): the 3 clips, with the `creative-director`'s fixes already applied. A timeout records `stills=approved (auto-approved (timeout))`, then the render.
- **Final** (before H2, unless `log.md` has `final=approved`): I can watch the English main (H1 runs first); `ok` records it, anything else stops; a timeout records it with a `!` flag.
- **Music:** the prompt's track, else the house rotation (`pipeline/music.md`), so there is no music question. An `audition` prompt line: Cut takes the audition's first passing track and flags it.

## Repair (the smoke alarm: Claude wakes only when something fails)
- **Triggers:** a stage `FAIL`; a batch that failed twice; a gate tool that errors (`check_cut.py`, a `script_match.py` that can't run), not a gate waiting for me; `claude -p` crashing twice; 3 `CONTINUE`s without progress; the A/V sync check.
- **Not triggers:** `FAIL voice-gate …` (the recording itself fails the voice-cleaning gate; a re-record may be needed): stop and notify. A usage limit: wait.
- **The run:** a fresh `claude -p` on **Sonnet only**, `--permission-mode acceptEdits`, the same allow/deny lists. Prompt: what failed at which step, the failing logs (read only their tails), the latest `### Handoff`, and this section. Its last line, exactly one: `REPAIRED <cause → fix · video|global>` or `GIVE_UP <why>`.
- **Scope:** video-only (a missing file, a bad prop or scene): edit only this project's folder (and its `-hi` twin). Global (a toolkit bug any video would hit, in `tools/`, `components/`, `pipeline/`, `templates/`, `config/`, `.claude/skills|agents`): fix that file in place so this run benefits, then run the tests that cover the changed files plus `tests/test_doc_lint.py`. If they fail, revert your own toolkit edits and `GIVE_UP`.
- **Hard rules:** fix the cause, never the symptom: put a missing input where it belongs. Never remove an audio or video track, a beat, a visual, a check or a gate to make something pass. Never relax a threshold (`tools/qa/*.json`, House numbers, brand rules). Never edit `raw/`, script lines, `.claude/settings.json`, hooks or `tools/autopilot.py`. No git commands. The driver puts back edits outside the scope and counts the run as `GIVE_UP`.
- **Loop:** after `REPAIRED` the driver re-runs the failed step. At most 2 repairs per failure point (same stage and step, per driver run); then `notify-send` + bell and stop. Re-running the same command resumes there.
- **Reporting:** no popups. `summary.md` opens with **Repairs**: what failed, cause → fix, video or global, files changed, tests run, tokens.
- **Global fixes after a finished run:** if the toolkit had no uncommitted changes when the run started (the driver records `git status`), the driver commits exactly the repaired toolkit files on `autofix/<project>-<date>`, pushes, opens a PR with `gh`, switches back to the starting branch and links the PR in the summary. It never merges. Otherwise the summary only lists the files.

## Hard checks the driver runs itself (a FAIL, never a flag)
- Rough-cut gate: `tools/cut/check_cut.py` first (picture, voice and EDL lengths).
- End of Deliver and H2: `tools/qa/av_sync.py --project` on every deliverable; their `--then-next` is waited for instead.

## Everything else decides itself (every mode, not only autopilot)
Length (`pipeline/take-selection.md`), the listening gate (`pipeline/voice-cleaning.md`), the approval stills (folded into the motion tests), the thumbnail plan, the carousel outline and look (only if asked), a missing HOOK TEXT and a twin beat needing a visual change: decide, log, flag in the summary.

## Gotchas
- Without `--detach` or tmux, closing the terminal (or the Claude session that started it) stops the driver; re-run resumes.
- A re-queued batch always runs again unless it finished with exit 0 and its file is unchanged; a finished run's exit code is never replayed.
