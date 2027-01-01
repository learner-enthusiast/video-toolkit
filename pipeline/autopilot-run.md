# Autopilot: running it

For `pipeline/autopilot.md` → Run it.

- The driver is plain Python (0 tokens). It wraps itself in `systemd-inhibit --what=sleep:idle`, reads `project-state.json`, and runs each stage as a fresh headless session: `claude -p "<stage prompt>" --model <config/model-routing.json → autopilot.stages> --output-format stream-json --verbose --permission-mode acceptEdits`, with the allow/deny lists in `.claude/settings.json` (never a full permission skip). The first stage's prompt also carries the editing prompt.
- Resume, GPU retry, Runs table: `pipeline/autopilot-resume.md`.
- Before each stage run it sets `project-state.json`'s stage (twin: H1 `cut`, H2 `deliver`) so tokens book right.
- **Resume:** run the same command again. State lives under `autopilot` in the English `project-state.json` (stages done, batches with their file hash and exit code, the pending step, auto-decisions); a finished stage or batch never runs twice.
- **Near a limit (98 % / 99 %):** the driver writes a short resume note and waits for the reset before the next run (`pipeline/usage-resume.md`).
- **Usage limits:** any limit message ("You've hit your 5-hour limit · resets 1:50am", weekly, usage) on a stage or repair run is never a failure: the driver logs it, sends a notification, sleeps until the printed reset (just passed: 3 min; none printed: 30 min) and resumes the same step.
- **While waiting** it does the work that needs no AI (`pipeline/offline-work.md`). By hand: `tools/autopilot.py projects/<name> --offline`.
- **Setup:** `raw/` + `log.md` is enough: the driver adds missing `/new-video` pieces (never overwrites) and, with no `editing-prompt.md`, saves the newest `work/prompts/` prompt that names the project (≥ 400 chars, unwrapped) as it.
- `--dry-run`: plan only.
- **Live progress** (0 tokens, read from the stream): a line per tool call and batch job start/end, a banner around each stage, and `still running` after 60 s of silence.
- Numbering, colours, the countdown, typing a comment and watching it implemented: `pipeline/autopilot-screen.md`.
- `--status` (another tab, read-only; `--watch`: live): `pipeline/autopilot-screen.md`.
- **Files** (`work/autopilot/` of the English project): `log.txt` (one line per step: time, stage, status, seconds, tokens; plus the progress lines), `live.json` (what `--status` reads), `summary.md` (Repairs first, then flagged beats, every auto-decision and flag, for me to review), `reply.txt` (my reply), `script_match.json`.
