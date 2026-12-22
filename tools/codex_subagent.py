#!/usr/bin/env python3
"""Run a creative-tier subagent (creative-director, vision-qa) on Codex, for a stage running on Codex
(pipeline/provider-notes-codex.md). Claude stages keep using the Agent tool.

usage: vt-python tools/codex_subagent.py <vision-qa|creative-director|worker> --task-file <file> [--image <png> ...]
       vt-python tools/codex_subagent.py <agent> --task "<text>" [--image …]

Runs `codex exec` on the creative tier (config/model-routing.json → codex.models.creative) with the agent's own
instructions (.claude/agents/<agent>.md body) and prints its final report. vision-qa is read-only; creative-director
may write (its .md says which files). If the run fails without a report (e.g. a GPT-6 Astra task ended by safety
monitoring, which the CLI can't resume), it re-runs ONCE on the production tier and records that for the autopilot
Repairs list (work/autopilot/safety-reruns.jsonl next to the limit flag). Never loops.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools import codex_runner as cr  # noqa: E402
from tools import providers as pv  # noqa: E402

AGENTS = {"vision-qa": "read-only", "creative-director": "workspace-write", "worker": "workspace-write"}
TIER = {"vision-qa": "creative", "creative-director": "creative", "worker": "worker"}


def instructions(agent: str) -> str:
    if agent == "worker":   # the Haiku-style batch worker: bounded, verifiable boilerplate only
        return ("Do exactly the task below, nothing else. You approve nothing creative and judge no quality. "
                "Do not touch raw/, script.md, brand.md, CLAUDE.md or anything outside the files the task names.")
    with open(os.path.join(ROOT, ".claude", "agents", f"{agent}.md"), encoding="utf-8") as f:
        text = f.read()
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).strip()   # drop the Claude frontmatter


def run_once(agent: str, model: str, effort: str | None, task: str, images: list[str]) -> tuple[int, dict, str]:
    prompt = (f"You are the `{agent}` subagent of this toolkit, run from Codex. Your instructions:\n\n"
              f"{instructions(agent)}\n\n---\n\nYour task:\n\n{task}")
    cmd = ["codex", "exec", "--json", "--profile", "autopilot", "-m", model, "-C", ROOT, "-s", AGENTS[agent]]
    if effort:
        cmd += ["-c", f"model_reasoning_effort={effort}"]
    for img in images:
        cmd += ["-i", img]
    # --image accepts multiple values, so terminate options before the prompt.
    cmd += ["--", prompt]
    env = dict(os.environ, VT_SUBAGENT=agent)
    env.pop("VT_LIMIT_FLAG", None)   # the limit flag is for the stage session, not this one
    # Nested exec needs writable SQLite state, installation_id and PATH aliases.
    # The stage sandbox mounts the user's Codex home read-only. Keep its existing
    # configuration and credentials by reference, and isolate child runtime files.
    parent_home = Path(env.get("CODEX_HOME") or Path.home() / ".codex")
    with tempfile.TemporaryDirectory(prefix="vt-codex-subagent-") as child_home:
        for name in ("config.toml", "autopilot.config.toml", "auth.json", "rules"):
            source = parent_home / name
            if source.exists():
                (Path(child_home) / name).symlink_to(source.resolve())
        env["CODEX_HOME"] = child_home
        rc, data, stderr, other = cr.stream(cmd, ROOT, env, lambda *a: None, lambda w: None)
    return rc, data, other or stderr


def record_rerun(agent: str, model: str, fallback: str, why: str) -> None:
    flag = os.environ.get("VT_LIMIT_FLAG")
    if not flag:
        return
    with open(os.path.join(os.path.dirname(flag), "safety-reruns.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M"), "agent": agent, "model": model,
                            "fallback": fallback, "why": why[:300]}) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("agent", choices=sorted(AGENTS))
    ap.add_argument("--task")
    ap.add_argument("--task-file")
    ap.add_argument("--image", action="append", default=[])
    a = ap.parse_args(argv)
    if os.environ.get("VT_PROVIDERS") == "claude":
        sys.exit("codex_subagent: this is a Claude-only run; use the Agent tool instead")
    task = a.task or ""
    if a.task_file:
        with open(a.task_file, encoding="utf-8") as f:
            task = f.read()
    if not task.strip():
        ap.error("give --task or --task-file")
    model, effort = pv.model("codex", TIER[a.agent], ROOT)
    rc, data, why = run_once(a.agent, model, effort, task, a.image)
    if (not data.get("result") or data.get("is_error")) and TIER[a.agent] == "creative":
        fallback, f_effort = pv.model("codex", "production", ROOT)
        sys.stderr.write(f"{a.agent} on {model} ended without a report (exit {rc}); re-running once on {fallback}\n")
        record_rerun(a.agent, model, fallback, why)
        rc, data, why = run_once(a.agent, fallback, f_effort, task, a.image)
    if not data.get("result"):
        sys.stderr.write(f"{a.agent}: no report ({why[-300:]})\n")
        return 1
    print(data["result"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
