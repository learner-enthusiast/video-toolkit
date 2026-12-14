# Usage-limit resume

**Goal:** near the Claude usage limit, save what the work is doing in a short note (0 tokens), and after the reset continue in a **fresh** run from that note, never from the old conversation.

**Thresholds** (`config/usage_limit.json`): 5-hour window ≥ 98 %, weekly ≥ 99 %.

## Where the percentage comes from (checked 2026-12-14, Claude Code 2.1.346)
- Hook input has no usage data.
- `claude -p … stream-json` emits `rate_limit_event` with `unifiedWindows.five_hour|seven_day.utilization` (0–1) and `resetsAt` (epoch). Seen live. Autopilot reads it.
- The status line JSON has `rate_limits.five_hour|seven_day.used_percentage` (0–100) and `resets_at`. `tools/hooks/usage_statusline.py` saves it to `.hook-state/usage.json` for the hooks. Not run under `-p`.

## Autopilot
- The driver keeps the latest windows. At the threshold it writes `work/autopilot/resume.md` (stage, tool call number, pending step, comment being applied, last 8 tool lines, running batches) and **waits for the reset before starting the next run**, so no run is cut off midway.
- A run that hits the limit anyway: the note is written, the driver sleeps until the reset, and the retry prompt carries the note (replaces the old "check log.md" line).
- A driver stopped during the wait leaves `resume.md`; the next start gives it to its first run once (max 36 h old).

## Interactive sessions
`tools/hooks/usage_checkpoint.py` (PostToolUse + Stop): at the threshold it writes `.hook-state/resume/<session>.md` (last prompt, last 8 tool calls, project + latest `### Handoff` line) and starts `tools/usage_resume.py` detached. That waits for the reset, then runs `claude -p` (Sonnet, `acceptEdits`) with only the note. It skips when the session's transcript changed after the note (you are back), when an autopilot driver is running, or when the note is gone; 3 attempts. Output: `.hook-state/resume/<session>.out`.
- Once per window and session (`*.armed` marker). Not armed under autopilot, in subagents, or in the restarted run (`VT_USAGE_RESUME=1`).
- Claude Code's own "Continue automatically at usage limit" keeps one open interactive session going; it does not survive closing the session and is off for `-p`. This covers the rest.

## Gotchas
- The status line only refreshes on activity: an idle session near the limit is not armed until its next tool call or turn end.
- A snapshot older than 15 min is ignored.
- Nobody reviews the restarted run's edits as they happen: its output file is the record.
