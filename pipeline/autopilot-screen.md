# Autopilot screen and log

Part of `pipeline/autopilot.md`. All of it is plain Python (`tools/autopilot_ui.py`): **0 tokens**. No prompt asks a model to log or report anything extra.

## Numbering
- Stage `n/total` (4, or 6 with the Hindi twin); every line shows it: `21:34 │ 2/4 Cut     │ …`.
- `run N` per stage (first, continuation, fix); `#NNN` tool calls per stage, counting on across runs and resumes.
- `batch N` (one per batch file), `job i/n`, `attempt 2/2`.
- Retries name their count: `repair 1/2`, `waiver 1/2`, `retry 1/1`, `stall 1/3`.

## Colours (terminal only; `log.txt` is plain)
Cyan stages · magenta batches · blue jobs · green done · red failed · yellow retries and pauses · bright magenta questions · bright green your comment. `NO_COLOR` turns them off; `FORCE_COLOR=1` keeps them in `driver.out`.

## Questions and your comment
- Every question states why, what to look at, and two numbered options: `1` OK, `2` comment what to change; also what `stop` and no reply do.
- `2` + Enter, then type **or paste** the comment (Ctrl+Shift+V) and press Enter. `2` **stops the timer for good**: nothing is auto-approved, and the driver waits for the comment however long it takes, then acts on it. A comment typed without `2` still counts.
- A live countdown (green, yellow under half, red in the last fifth). A detached run prints time left each minute; `--status --watch` in another tab ticks every second.
- **Until `2` is chosen, every key restarts the countdown. Text typed but not sent when it ends counts as your comment**, not as silence.
- Enter sends. A pasted block stays one comment; end a typed line with `\` for another line. Keys pressed before the question are dropped.

## After your comment
- It is shown back word for word, numbered, with what happens next.
- If it starts a fix run, every line of that work carries `🛠N`, and the run's own messages show as `💭` (screen only).
- When the fix run ends: the files changed on disk and the run's report, also kept in `work/autopilot/comments.md`. The driver does not check that the report is true: watch the result.

## --status detail
`--status` (another tab, read-only): stage, minutes, last 10 actions, running batch jobs, GPU, any waiting gate, repairs so far (`--watch`: live); reads `work/autopilot/live.json` and `log.txt`.
