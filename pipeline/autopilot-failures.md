# Autopilot failures (3 minutes, then waived)

Part of `pipeline/autopilot.md`. **No reply from me is approval**: the run goes on. This includes the voice-cleaning gate. Never read an unanswered failure as "not approved".

Whatever would stop the run (voice gate, A/V sync and final QA `fail` included) waits `GATE_WAIT`: `stop` stops, other text is a fix run, silence or `ok` waives it (my standing approval). A stage session never waives anything itself: it ends `FAIL`, and only the driver's "It was waived" prompt lets the next run go on.
- Final QA `fail` gets one re-run first; a voice-gate fail, one after the first silence (what a voice waiver covers: `pipeline/voice-cleaning.md` → Approval).
- A failed check (gate tool, A/V sync, final QA) counts as passed; a waived final QA is logged `pass (waived …)`, so the twin starts.
- Anything else re-runs the stage; after 2 waived re-runs, the next failure skips it.
- `summary.md` has each waiver as a `!` line, skipped stages on top. Never edit reports, thresholds or tests to look passed.
