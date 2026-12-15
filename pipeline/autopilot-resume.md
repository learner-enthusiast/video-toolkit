# Autopilot: resume and GPU retry

Part of `pipeline/autopilot.md`. Plain Python in `tools/autopilot.py`: 0 tokens.

- **Resume** (`config/context.json` → `autopilot`): a continuation after `WAIT_BATCH` resumes the yielding session (`claude -p --resume <id>`, the batch report as the prompt) if (gap since the yield ≤ `resume_max_gap_s` AND its last context < `resume_max_ctx_tokens`) OR context < `resume_cold_ctx_tokens` at any gap. Never across a usage-limit wait, a repair run, a stage change, a fix run or `CONTINUE`; a failed resume starts fresh. The step line says `resumed` or `fresh`. `session_brief.py` prints nothing on `source=resume`.
- **GPU retry:** a batch whose failed job's `.log` shows GPU busy / OOM / a CUDA error is re-run once by the driver after up to 60 s for free VRAM, before any Claude session; it counts as failure 1 of 2.
- **Runs table:** `summary.md` opens with it; rows come from `ap["run_stats"]`.
