"""The usage flag between tools/autopilot.py and the agent's hooks (pipeline/provider-failover.md).

The driver reads usage from the provider's stream; at the threshold it writes the flag file (path in the run's
VT_LIMIT_FLAG env). Claude's PostToolUse hook (tools/hooks/usage_checkpoint.py) and Codex's
(tools/hooks/codex_hook.py) then tell the agent to stop and fill in its part of the limit log. Plain code, 0 tokens.
"""
from __future__ import annotations

import json
import os
import re

AGENT_START = "<!-- agent part: fill in below -->"
AGENT_END = "<!-- end of agent part -->"
AGENT_HEADINGS = ("In progress", "Next", "Decisions and approvals", "Problems and fixes tried")
PLACEHOLDER = "(not written)"


def raise_flag(path: str, provider: str, window: str, util: float, log_path: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"provider": provider, "window": window, "util": util, "log": log_path}, f)


def clear_flag(path: str) -> None:
    for p in (path, path + ".stopped", path + ".stopfailure"):
        try:
            os.remove(p)
        except OSError:
            pass


def read_flag(env) -> dict | None:
    path = env.get("VT_LIMIT_FLAG")
    if not env.get("VT_AUTOPILOT") or not path or not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            flag = json.load(f)
    except (OSError, ValueError):
        return None
    flag["_path"] = path
    return flag if isinstance(flag, dict) else None


def agent_part_written(log_path: str) -> bool:
    """True when the agent filled 'Next' in the limit log (the one field a resume cannot do without)."""
    try:
        with open(log_path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return False
    part = text.split(AGENT_START, 1)[-1].split(AGENT_END, 1)[0] if AGENT_START in text else ""
    m = re.search(r"^### Next\s*\n(.*?)(?=^### |\Z)", part, re.M | re.S)
    return bool(m and m.group(1).strip() and PLACEHOLDER not in m.group(1))


def instruction(flag: dict) -> str:
    log = flag.get("log") or "work/autopilot/resume.md"
    return (f"USAGE LIMIT ({flag.get('provider')} {flag.get('window')} at {float(flag.get('util') or 0):.0%}): "
            f"start no new tool call except this one: edit `{log}` and fill in only the part between "
            f"'{AGENT_START}' and '{AGENT_END}' (### {' · ### '.join(AGENT_HEADINGS)}), a few short lines each. "
            f"'Next' is the exact next action or command. Then end your turn with the status line CONTINUE.")


def post_tool_text(env) -> str:
    flag = read_flag(env)
    if not flag or agent_part_written(flag.get("log") or ""):
        return ""
    return instruction(flag)


def stop_reason(env, already_continued: bool) -> str:
    """The Stop hook's block reason: once, while the agent part is still empty."""
    flag = read_flag(env)
    if not flag or already_continued or agent_part_written(flag.get("log") or ""):
        return ""
    marker = flag["_path"] + ".stopped"
    if os.path.exists(marker):
        return ""
    try:
        with open(marker, "w", encoding="utf-8") as f:
            f.write("1")
    except OSError:
        return ""
    return instruction(flag)
