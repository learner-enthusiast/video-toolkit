# Delegation

**Goal:** the Sonnet session makes every decision; mechanical work goes wherever it costs the fewest tokens.

## 1. Who does what

| Work | Who |
|---|---|
| One command or small edit: ffprobe, renames, proxies, `log.md`, SRTs (`tools/captions/make_srt.py`), scaffolding (`tools/scaffold_remotion.py`), social JSON, a logo into `icons/` + its row | **Claude, directly.** One Bash call costs less than usage check + canary + launch + monitor + verify. |
| Multi-file boilerplate from a **final** spec | CLI chain (§2). Claude reviews every line before use. |
| Web captures: `tools/capture_sources.mjs`, the exact command in `pipeline/web-capture.md` | `tools/jobs/batch.sh` (§5), in Prep. No LLM runner; no model reads the pages. |
| Heavy jobs: voice cleaning (`tools/clean_audio.py`, exact command from `pipeline/voice-cleaning.md`), final renders, Whisper, final encodes, video-inspect, installs | `tools/jobs/batch.sh` (§5). No LLM runner. Never the chain: its timeouts, sandboxes and quotas can kill a long GPU job. |

**Never delegated:** script, cuts, storyboard, creative take, layout states, `brand.md`, final visuals, render settings, QA, the voice-cleaning gate decision, final vision judgment, or anything on screen not yet reviewed. (`creative-director` and `vision-qa` are the creative tier, not delegation.)

## 2. Boilerplate chain

Copilot → Codex → cursor-agent (canary) → Haiku subagent (only when all three are unavailable or failing). If the permission classifier refuses a tool, try the next, else write it yourself and say so. Never work around a refusal.

A stage running on Codex skips Codex in this chain and ends it with its own worker (`pipeline/provider-notes-codex.md`). A Claude-only autopilot run skips Codex too (`VT_PROVIDERS=claude`).

## 3. Per-tool commands (verified on this machine, Nov 2026)

| | Copilot CLI | Codex CLI | cursor-agent |
|---|---|---|---|
| Install (global) | `npm i -g @github/copilot` | `npm i -g @openai/codex` (or the standalone installer) | `curl https://cursor.com/install -fsS \| bash` |
| Login check | `gh auth status` and `copilot login` once | `codex login status` → `Logged in using ChatGPT` | `cursor-agent status` → `Logged in as …` |
| Non-interactive run | `copilot -p "<task>" --allow-all-tools --no-ask-user --no-color --max-ai-credits <n> --usage-output-file <json>` | `codex exec --json -s workspace-write -C <dir> --skip-git-repo-check --ephemeral -o <last-msg-file> "<task>"` | `cursor-agent -p --force --sandbox disabled --workspace <dir> --output-format text "<task>"` |
| Scope to the project | run with `cwd` = project dir; without `--allow-all-paths` it stays in cwd (add more with `--add-dir`) | `-C <dir>` + `-s workspace-write` (use `-s read-only` for pure reads) | `--workspace <dir>`. `--sandbox enabled` **fails here** (AppArmor), so scope is by prompt only: keep tasks tiny |
| Usage check | `gh api /copilot_internal/user` → `.quota_snapshots.premium_interactions.percent_remaining` and `.quota_reset_date` | `codex login status`, then the `rate_limits` object in the newest `~/.codex/sessions/*/*/*/rollout-*.jsonl` (see below) | **none confirmed** (`cursor-agent about` shows login and tier only). Its check is the **canary**, below |
| Hard spend cap | `--max-ai-credits <n>` (**minimum 30**; a probe-sized task used ~0.3) | none (use the timeout) | none (use the timeout) |
| Limit/auth errors to grep | `quota`, `rate limit`, `429`, `premium`, `exceeded`, `not authenticated`, `login` | `rate_limit_reached_type` non-null, `usage limit`, `429`, `not logged in`, `"type":"error"` | `usage limit`, `rate limit`, `429`, `not logged in`, `Error:` |

**Check usage before every delegation.** Skip a tool that is low or unreadable (don't retry it) and say why in `log.md`.
- **Copilot:** OK at `percent_remaining ≥ 15` with no overage needed; endpoint error = unreadable.
- **Codex:** OK when logged in, `rate_limit_reached_type` is null and any `used_percent` is < 85 (`grep -o '"rate_limits":{.*' <newest rollout> | tail -1`). Often partial on this plan: one small chunk per call.
- **cursor-agent:** no usage command, so before **each** use: `timeout 60 cursor-agent -p --force --sandbox disabled --workspace <dir> "Reply with exactly: OK"`. On `OK`, send **one** small chunk (timeout ≤ 300 s).
- Size each chunk to finish on its own.

## 4. Running one

Non-interactive, in the background, with a hard timeout, output to `projects/<name>/work/delegation/<NN>-<tool>-<task>.log` ending in `EXIT <code>`. The prompt names the exact files, the expected output (name and format) and "Do not touch `raw/`, `script.md`, `brand.md`, `CLAUDE.md`, or anything outside `<dir>`." A limit/auth error from the table, no output for 120 s or a permission prompt → kill it and re-run the chunk on the next tool. Verify every result yourself, and log task, tool, usage before, result and fallback in `log.md`.

## 5. Heavy jobs: `batch.sh`
Voice cleaning, renders, Whisper, final encodes, video-inspect and installs always run through `tools/jobs/batch.sh` in the background: no runner subagent, no polling, no changed settings. Under autopilot the stage yields `WAIT_BATCH` and the driver runs it (`pipeline/autopilot-stage.md`).

1. Claude writes the exact batch to `work/jobs/<stage>.batch`, one job per line: `NN-name | timeout-seconds | output-path | [lane |] command`. Every GPU command is wrapped in `gpu-run`, with all flags and paths. Commands run from `work/`.
2. Launch it with the **Bash tool in the background** (`run_in_background: true`): `tools/jobs/batch.sh projects/<name>/work/jobs/<stage>.batch` (toolkit-root path).
3. **Don't poll.** You are notified when it ends. Then read **one** table: `vt-python tools/job_report.py projects/<name>/work/jobs` (one job: its `.status`), and verify outputs (ffprobe streams and duration, size). Read a `.log` only on a failure or an odd number (duration off by > 1 frame, wrong fps/resolution, loudness outside House numbers, tiny file).
4. Change settings only for a diagnosed reason. Installs are global.

**Lanes (optional field).** A batch without one runs as always: one job at a time, in file order. With lanes, jobs run side by side when the machine has room; same commands, same outputs.

| Lane | Slots | Jobs |
|---|---|---|
| `gpu` | 1 | Whisper, MMS/CTC align, CUDA voice cleaning, every Remotion/ANGLE render or still batch, torch, CUDA rembg |
| `enc` | shares the `gpu` slot unless `nvenc_beside_render` | NVENC encodes |
| `cpu` | `max(1, cores/2 − 1)` beside a `gpu` job, else `cores − 1` | ffmpeg CPU work (loudness, decode checks, motion strips, contact sheets), OCR video-inspect, `fill_check` + layout QA (`--quiet`, `REMOTION_GL=swangle` probe; never holds up the final render), python checks, `--gl=swangle` stills |
| `net` | 2 | downloads, Playwright web captures, logo fetches |

- Options after the lane: `mem=6G` (default 1G), `after=02-clean+03-whisper` (earlier jobs only), `excl` (runs alone). rembg/birefnet: `gpu,mem=9G,excl` (never beside a render).
- A job starts when its lane has a slot, its `after` jobs are done, `MemAvailable` > mem + 1 GB and the 1-min load < cores × 0.9. A line without a lane in a laned batch runs alone after every earlier line.
- The first failure stops new starts; running jobs finish; the rest are `skipped`. Exit codes: 0 done · 1 failed · 2 bad file · 3 another batch here. Each job still writes `<id>.log` and `<id>.status` (now with `lane=`, `started=`, `waited=`).
- `config/machine.json` (gitignored; `tools/jobs/machine_probe.py` writes it on the first batch; see `config/machine.example.json`) holds `cores`, `ram_gb`, `vram_gb`, `gpu_name`, `remotion_concurrency` and `nvenc_beside_render` (false until proven). `flock` (one batch per folder) and `gpu_wait.sh` (shared card) stay. Same-output GPU jobs (Whisper, video-inspect, cleaning, CTC, music checks) go through `gpu_or_cpu.sh` (`pipeline/gpu.md`); renders never.

Prep (cleaning, then a second batch for Whisper once the gate in `pipeline/voice-cleaning.md` has passed; a Hindi recording in `raw/` joins both, after the English):
```
01-clean    | 3600 | audio/clean/recording-01.wav | gpu        | <toolkit>/tools/jobs/gpu_or_cpu.sh gpu-run vt-python <toolkit>/tools/clean_audio.py …
02-clean-hi | 3600 | audio/clean/recording-02.wav | gpu,after=01-clean | <toolkit>/tools/jobs/gpu_or_cpu.sh gpu-run vt-python <toolkit>/tools/clean_audio.py …
03-capture  | 1800 | assets-web/                  | net        | node <toolkit>/tools/capture_sources.mjs …
```
Render chain (Compose end; the chain overlaps its own CPU checks):
```
01-render   | 7200 | ../out/<name>_9x16.mp4       | gpu        | bash <toolkit>/tools/jobs/render_chain.sh
```
Deliver (beside a running render, nothing here needs the final file):
```
01-srt      | 300  | ../out/<name>_9x16.srt       | cpu        | vt-python <toolkit>/tools/captions/make_srt.py …
02-covers   | 1800 | ../out/thumbnail/            | cpu,mem=3G | REMOTION_GL=swangle bash … (stills, --gl=swangle)
03-logos    | 300  | <toolkit>/icons/logos/x.svg  | net        | curl -fsSL … -o …
```

`tools/jobs/run.sh` writes each `<NN>-<job>.log` and, only when the job ends, its `.status`. `batch.sh` clears old results and won't start beside another batch in the same folder.

## Gotchas
- Never stop jobs with `pkill -f <pattern>`: it matches your own shell and other sessions' identical scripts. `pgrep -f`, check `readlink /proc/<pid>/cwd`, kill only this project's PIDs.
- A delegated "verified SVG" can be a docs-template placeholder (grep `docusaurus|mintlify|<text`, view a still); use the product's README or brand-folder logo, not a GitHub avatar.
- Non-interactive Copilot can't write outside its cwd: launch icon tasks from the toolkit root, and grep a stalled run's log for `Denied`.
