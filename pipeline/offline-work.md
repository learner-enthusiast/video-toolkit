# Offline work at a usage limit

**Goal:** while the AI is at its limit, this machine does the work that needs no AI, so it is done when the AI returns.

## When
- Autopilot: during every usage-limit wait (`tools/autopilot.py` → `offline_work`).
- By hand: `tools/autopilot.py projects/<name> --offline` (no AI calls, then exits).
- Interactive sessions: before `tools/usage_resume.py` waits, for the current project.
- Off: `"offline_work": false` in `config/usage_limit.json`.

## What it does, in order
1. **Unrun batches** of this project (`work/jobs/*.batch` written in the interrupted stage; by hand: last 36 h).
2. **Prep** (`tools/prep.py`: voice cleaning, Whisper, web captures) of every project with a recording in `raw/` and an `editing-prompt.md` that was never started.

Cut, storyboard, scene code, visual QA and every approval need the AI or you: they are not done offline.

## Rules
- A batch is held back when it calls an AI tool, renders without an approved storyboard, or is the final render without approved motion tests.
- A failed offline batch does not count as one of its two tries.
- An offline batch runs again if `work/remotion/src` or `work/config` changed after it finished.
- No new task starts after the reset time; the running one finishes first, so the AI may resume later than the reset.
- The next AI run is told what was done.
