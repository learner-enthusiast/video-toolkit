# Handoff: `tools/prep.py` (Prep without Claude on a normal run)

Branch `toolkit/prep-driver`, based on `toolkit/prep-fallback-capture-rerun` (eb909e4: CPU fallback for voice
cleaning, capture re-run exits 0, 150 s archive timeout). Neither branch is pushed yet. Delete this file in the
commit that finishes the work.

## Goal
Autopilot runs `vt-python tools/prep.py projects/<name>` before it starts a Claude Prep session. Exit 0 → Prep is
done (STAGE_DONE), no Claude. Any other exit → Claude's Prep session starts as today, with prep.py's last lines
passed in as the continuation note (`extra`), so it picks up where the script stopped. Same outputs, same gate
rules (`pipeline/voice-cleaning.md`); never weaker checks.

## Evidence (tinder-geosharding, 2026-12-13)
Claude Prep cost ≈ $2.65 + a $0.55 repair, ~90 tool calls, all mechanical. Every Prep file Claude wrote is in
`projects/tinder-geosharding/work/`: `scripts/make_script.py` (prompt → script.md, project-specific),
`jobs/prep.batch`, `jobs/prep-whisper.batch` (copy their exact command lines), `scripts/dump_transcript.py`,
`scripts/append_handoff.py`, `logs/probe.md`, and the Prep handoff in `../log.md`.

## Phases (each idempotent: skip when its outputs exist and are newer than its inputs)
1. **script** — if `script.md` is missing: convert `editing-prompt.md` deterministically. Unescape Google-Docs
   markdown (`\[ \] \~ \*`). Beats: `[B07 | mm:ss–mm:ss | STATE(| HOOK)?]` with or without backticks, `· "line"`,
   `→ cue`; HOOK TEXT / HOOK VISUAL lines; `## Sources` only in the template's code-block form. Spoken lines are
   copied verbatim (CAPS → `**CAPS**` accent marks, as make_script.py does). Validate with
   `tools/script_beats.py` (ids in order) and assert every spoken line appears verbatim in the prompt. Sources in
   prose, no Glossary, or any parse doubt → exit 10 `NEEDS_CLAUDE script: <reason>` (Claude writes script.md,
   then autopilot reruns prep.py for the rest). Hindi section → `tools/twin/new_twin.py` +
   `tools/twin/save_hindi_script.py <project> editing-prompt.md`.
2. **inventory** — `raw/` videos/audio; the one whose name contains `hindi` → twin recording-01, the other →
   recording-01. More than one English recording or unclear names → exit 10.
3. **preflight** — `tools/voice_preflight.py`; exit 1 → exit 1 with its FAIL lines (never install anything).
4. **batch 1** — `asset_cache.py voice-lookup` per recording (hit → no clean job). Write `work/jobs/prep.batch`:
   clean EN (`gpu_or_cpu.sh gpu-run`), clean HI (`PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`,
   `gpu_or_cpu.sh`, `after=` EN), capture (`net` lane, `--color-scheme dark` on a dark brand), CFR proxy (`enc`).
   Run `tools/jobs/batch.sh` in the foreground; non-zero → exit 1 with `job_report.py` output.
5. **gate** — implement every "Required report checks" bullet of `pipeline/voice-cleaning.md` in code, plus the
   tone-change ±6 dB and the headroom-only warning rule. Known setup = the Known setups row's signature
   (ffprobe + L/R correlation ≈ 1.000); no match → line in `work/autopilot/flags.md`, not a failure.
6. **batch 2** — `work/jobs/prep-whisper.batch` exactly as tinder's (EN A plain / B VAD / C disfluency prompt;
   HI source + source_vad in the twin), `--initial_prompt` from the script's Glossary first bullet +
   "Bye bye, sayonara!". Run in the foreground.
7. **close** — `voice-store` each passed recording; transcript check = word count + `tools/qa/script_match.py`
   score of pass A vs script (informational: raw takes include retakes); per-recording handoff table
   (voice-cleaning.md → Handoff); append the `log.md` entry (Changes / Decisions / Not done / Handoff,
   `pipeline/project-log.md`); `tools/project_state.py set-stage … prep` and `sync-handoff`; print `STAGE_DONE`.

## Autopilot hook (tools/autopilot.py, `run()`, ~line 1112)
Before `self.run_claude(...)`: if `stage == "prep"` and no pending batch/gate, run prep.py (log it like a batch:
`self.say`, `self.log(stage, "prep.py …")`). rc 0 → `self.stage_done(ap, stage)`, `continue`. Else put its last
40 lines into `extra` ("prep.py stopped: … continue from there") and run Claude as usual. `--dry-run` shows
"Prep · tools/prep.py (Claude only if it stops)".

## Tests and docs
`tests/test_prep.py`: script conversion on the template and on an escaped Google-Docs prompt (tinder's
`editing-prompt.md` minus prose sources), the NEEDS_CLAUDE cases, gate checks on a good and a bad report JSON,
batch text. Run `vt-python -m unittest discover tests` (no pytest in the venv). Docs: `pipeline/stages.md` Prep
row, `pipeline/autopilot.md`, `pipeline/model-routing.md` (Prep = deterministic first). Keep `CLAUDE.md` ≤ 9 KB
and pipeline files ≤ 10 KB (`tests/test_doc_lint.py`).

## Verify on real data
Re-run phases 4–7 on a copy of tinder-geosharding (`/tmp` scratch project with symlinked raw/) and diff the
batch files and gate result against the ones Claude produced.

## Next after this (from the 2026-12-13 cost review)
2. Promote tinder's Cut helpers (`runs.py`, `win.py`, `beats.py`, `mk_cutlist.py`) into `tools/cut/`.
3. Deliver batch template + promote `av_diag.py` / `av_range.py` into `tools/qa/`.
