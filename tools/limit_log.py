"""The limit log: one fixed template, the same for both providers (pipeline/provider-failover.md → Limit log).

Autopilot writes its own part from its state after every finished run, and again when usage crosses the threshold
(0 tokens). The agent fills in only the part between the markers (tools/limit_flag.py tells it when). A switch to
the other provider, or a resume after a reset, starts a fresh session whose prompt carries this log.
"""
from __future__ import annotations

import os
import re
import time

from tools.limit_flag import AGENT_END, AGENT_HEADINGS, AGENT_START, PLACEHOLDER

MAX_CHARS = 7000
RESUME_RULES = (
    "Read this log first; do not re-explore the repo. If 'Next' below is filled in, continue from it. If it is empty "
    "or stale, re-run the step from its start. Every step must be safe to re-run: never apply the speed-up or a cut "
    "twice (check the work files first), never reuse a half-written output (re-make it), and never start a batch "
    "job again that is finished or still running (`vt-python tools/job_report.py <jobs dir>`; a job without a "
    ".status whose log is still growing is running). Gates (rough cut, motion tests, storyboard) behave the same on "
    "both providers: a provider change never approves anything.")


def agent_part(text: str) -> str:
    """The agent's section of an existing log (markers included), '' when absent."""
    m = re.search(re.escape(AGENT_START) + r".*?" + re.escape(AGENT_END), text, re.S)
    return m.group(0) if m else ""


def empty_agent_part() -> str:
    body = "\n".join(f"### {h}\n{PLACEHOLDER}\n" for h in AGENT_HEADINGS)
    return f"{AGENT_START}\n{body}{AGENT_END}"


def build(*, project: str, stage: str, provider: str, model: str, why: str, done: list[str], runs: str,
          batches: list[str], running: list[str], files: list[str], recent: list[str], keep_agent: str = "") -> str:
    clock = time.strftime("%Y-%m-%d %H:%M %Z")
    sec = [f"# Limit log · {project} · {stage}",
           f"Written by autopilot for {provider} ({model}) at {clock}. Why: {why}.", "",
           "## How to resume", RESUME_RULES, "",
           "## Project, stage and step", f"`{project}`, stage {stage}. {runs}", "",
           "## Done", *(f"- {d}" for d in done or ["(no stage finished yet)"]), *(f"- batch: {b}" for b in batches), "",
           "## Running background jobs", *(f"- {r}" for r in running or ["(none)"]), "",
           "## Files changed in this stage", *(f"- {f}" for f in files[:40] or ["(none)"]), "",
           "## Last tool calls (oldest first)", *(f"- {c}" for c in recent[-8:] or ["(none)"]), "",
           "## Agent part (in progress, next, decisions, problems)",
           keep_agent or empty_agent_part(), ""]
    text = "\n".join(sec)
    if len(text) > MAX_CHARS:   # keep the agent part and the rules; trim the lists in the middle
        head, tail = text.split("## Files changed", 1)[0], text.split("## Agent part", 1)[1]
        text = head + "## Files changed in this stage\n- (list cut: see git status)\n\n## Agent part" + tail
    return text


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def read(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""
