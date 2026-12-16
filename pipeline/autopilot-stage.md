# Autopilot: what a stage run does

Nobody is watching. This is the whole contract; the driver's own rules are not yours to read.

## Status line
End your last message with exactly one line:

| Status | When |
|---|---|
| `STAGE_DONE` | stage finished, handoff written |
| `WAIT_BATCH <batch file>` | heavy work queued; yield it, never run or poll it yourself |
| `WAIT_BATCH <batch file> --then-next` | handoff written, stage done, only the batch remains (Compose's final render) |
| `GATE rough_cut <cut transcript> <rough cut video>` · `GATE motion <clip> <clip> <clip>` | needs approval; the driver runs the gate, no reply in 3 min means OK |
| `GATE storyboard <work/storyboard.md>` | the storyboard is written; only the user's reply approves it |
| `CONTINUE` | context handoff mid-stage |
| `FAIL <reason>` | a real error only: GPU check fails, missing input, a tool refuses |
| `FAIL voice-gate <reason>` | the recording itself fails the voice-cleaning gate |

## Rules
- **Never ask.** Decide, log it in `log.md`, add one line to `work/autopilot/flags.md`: `- <stage> · <what> · <why>`. `- ! <beat> · …` puts it at the top of the summary.
- **Storyboard first (Compose).** Until `log.md` has `storyboard=approved`, do only scaffold, timeline and caption data: no scenes, stills, sound map or motion tests. Then yield `GATE storyboard work/storyboard.md`. A Hindi twin has no storyboard gate.
- **Handoff first.** Before `WAIT_BATCH`, `GATE` or `CONTINUE`, write a short `### Handoff` in `log.md`: what is done, what the next run does, `Next step reads: <files>`. A fresh or resumed run picks up from it.
- **No waiting on batches in a session:** no background launch, no polling. A batch that fails twice is a failure.
- A continuation reads only the files named in `Next step reads:` (plus `brand.md`) first; others only if a step needs them.
- Never edit `raw/`. Never relax a threshold, drop a check or a gate to pass.
- A failure repairs itself; you do not repair the driver or `tools/autopilot.py`.
