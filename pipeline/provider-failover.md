# Provider failover (Claude → Codex)

**Goal:** when one provider reaches its usage limit, autopilot carries on with the other from a short written log, never from the old conversation. Autopilot only; interactive sessions still wait and resume (`pipeline/usage-resume.md`).

## Modes
`tools/autopilot.py projects/<name> --providers claude|codex|both [--start claude|codex]`

| Mode | At a limit | The other provider |
|---|---|---|
| `claude` | waits for Claude's reset | never used |
| `codex` | waits for Codex's reset | never used |
| `both` | the failover below; `--start` picks who begins (default Claude) | used |

- No flag and no saved mode: asked once at launch (Enter = both, starting on Claude). Without a terminal: the same default.
- The mode and current provider are saved in the run's state; a restart keeps them unless a flag is passed. `--dry-run`, `--status` and `summary.md` show them.
- Single mode: no failover, no live check and no delegation to the other one (its cheap model is replaced by this provider's). The limit log is still written at the threshold.
- Enforced: the prompt says so; a Claude-only run disallows `codex` commands and `codex_subagent.py` refuses; the Codex hook refuses `claude` commands in a Codex-only run.

## Choosing the provider in `both` (`tools/providers.py`)
- State is account-wide: `.hook-state/provider.json` (current, blocked-until, last windows). A new run starts on Claude.
- Stay on the current provider until it is blocked. A reset on the other side never triggers a switch.
- Blocked: live-check the other one; free → switch. Neither free → wait for the earliest reset, live-check that provider, run on it.
- Thresholds: `config/usage_limit.json`, the same for both (5-hour and weekly windows).
- Live check: Claude, one Haiku-tier line; Codex, `account/rateLimits/read` on the app-server (0 tokens), else one worker-tier line. An unreadable provider counts as not free.

## During a run
1. The driver reads usage from the stream (Claude) or the session log (Codex).
2. At the threshold it writes the limit log and raises a flag (`work/autopilot/limit.flag`, path in `VT_LIMIT_FLAG`).
3. The agent's PostToolUse hook says to fill in its part and end with `CONTINUE`; Stop asks once more if `Next` is still empty.
4. The next step picks the provider again and starts a **fresh** run whose prompt carries the log.

A run that hits the limit anyway takes the same path with the driver's part only. Claude's `StopFailure` hook is a backstop for a limit message the driver misses.

## Limit log (`work/autopilot/limit-log.md`, `tools/limit_log.py`)
- One template for both providers. The driver writes its part after every run and at the threshold (0 tokens).
- The agent fills only between the markers: In progress · Next · Decisions and approvals · Problems and fixes tried.
- Every step must be safe to re-run. **A provider change never approves a gate.**

## Runner (`tools/codex_runner.py`)
- `codex exec --json --profile autopilot -m <model> -C <toolkit>`, stdin closed. `pipeline/provider-notes-codex.md` is prepended to every prompt.
- Tool calls and rate limits come from the session log, so never run it with `--ephemeral`.
- Codex runs are never resumed: each one is fresh.
- A creative-tier run that ends without a report is re-run once on the production tier and listed under Repairs.
- `vision-qa`, `creative-director` and the worker run through `tools/codex_subagent.py`.
- Models: `config/model-routing.json` → `codex` (`vt-python tools/model_verify.py --codex`).

## Permissions
| Piece | What it does |
|---|---|
| `config/codex/autopilot.config.toml` | workspace-write sandbox, never ask, `CLAUDE.md` as project doc, network on, Warp plugin off |
| `.codex/rules/autopilot.rules` | generated from `.claude/settings.json` by `tools/codex_rules.py` (which prints the gaps): refuses destructive and outward commands; runs `gpu-run`, `npx remotion` and the subagent helper outside the sandbox |
| `.codex/hooks.json` → `tools/hooks/codex_hook.py` | refuses writes to `raw/` and scene writes before storyboard approval; carries the usage flag |

No git or `gh` allow rules: the driver makes the autofix commits and PRs itself.

## Setup (once per machine)
1. `codex login`, then `vt-python tools/codex_setup.py` (profile, `.agents/skills` links, rules and model checks). Re-run after `.claude/settings.json` or the profile changes; a rules change also needs `vt-python tools/codex_rules.py`.
2. Trust the hooks: start `codex` in the toolkit, run `/hooks`.
3. Ubuntu 24.04+: check `bwrap --ro-bind / / --unshare-user true`. On `setting up uid map: Permission denied`, allow `bwrap` alone:
   ```
   sudo apt install apparmor-profiles apparmor-utils
   sudo install -m 0644 /usr/share/apparmor/extra-profiles/bwrap-userns-restrict /etc/apparmor.d/
   sudo apparmor_parser -r /etc/apparmor.d/bwrap-userns-restrict
   ```
4. Hook probe (after a Codex upgrade): `touch .hook-state/codex-hook-probe`, run the Runner command on the worker tier with one shell command. `.hook-state/codex-hook-probe.log` must show PreToolUse, PostToolUse and Stop, and the answer must end in `HOOKPROBE-OK`. Delete both files.

## Not yet proven
No real run has covered: GPU, Whisper, render and Playwright under Codex; a threshold switch; a kill mid-render; a full short video on Codex.

## Gotchas
- A broken Codex sandbox still exits 0: the command fails inside the turn. Check step 3 before blaming the run.
