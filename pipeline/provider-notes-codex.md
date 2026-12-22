# Provider notes · Codex

You are running on **Codex**, not Claude Code (`pipeline/provider-failover.md`). `CLAUDE.md` and the pipeline files name Claude-only things; on Codex they mean this:

| The docs say | On Codex |
|---|---|
| `Read`, `Grep`, `Glob` | shell: `sed -n`, `rg`, `ls`, `find` (the same "read ≤ N lines" rules hold) |
| `Edit`, `Write` | `apply_patch` |
| Bash tool, `run_in_background` | the shell; heavy jobs still go through `WAIT_BATCH` (the driver runs `tools/jobs/batch.sh`) |
| `vision-qa` / `creative-director` subagent (Agent tool) | `vt-python tools/codex_subagent.py vision-qa --task-file <file> --image <png> …` (or `creative-director`); same tasks, same rules: never open made images yourself |
| Haiku subagent (boilerplate chain's last resort) | `vt-python tools/codex_subagent.py worker --task-file <file>` (gpt-6-luna) |
| Boilerplate chain Copilot → Codex → cursor-agent → Haiku | Copilot → cursor-agent → worker. Never Codex: it is this session's own allowance |
| `WebFetch`, `WebSearch` (e.g. the remocn skill) | `curl -sL <url>` (network is on) or Codex's own web search |
| Slash commands, skills (`/reel`, `/cut-video` …) | `.agents/skills/<name>/SKILL.md`: read it and follow it |
| Opus / Sonnet / Haiku | gpt-6.3-astra / gpt-6.2-sol / gpt-6-luna (`config/model-routing.json` → `codex`) |

## Limits of this sandbox
- You write inside the toolkit only. `raw/` is refused by a hook; so are scene writes before the storyboard approval.
- `rm -rf` is refused: inside `work/` use `rm -r`. `git push`, `git reset --hard` and `sudo` are refused; commits and PRs are the driver's job.
- GPU and Remotion run outside the sandbox only as `gpu-run <tool> …` and `npx remotion …`; never `gpu-run bash|python|vt-python -c`.
- Submit each GPU or Remotion command in its own `exec_command` call, with no shell assignments, chaining, pipes or redirects. Compound commands can run sandboxed and hide the GPU. Batch independent calls with `Promise.allSettled`.
- No approval prompts exist here: a refused command fails. Don't work around a refusal; say so in `log.md` and in your status line.

## Usage limit
If a tool result says **USAGE LIMIT**, start nothing new: fill in the agent part of the limit log it names, then end with `CONTINUE`. A provider change never approves a gate.
