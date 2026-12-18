#!/usr/bin/env python3
"""Codex hooks (.codex/hooks.json) for this repo: one dispatcher, so hooks.json never changes and the hooks stay
trusted (Codex records trust against the hooks.json entry; this script's code can change freely).

- PreToolUse: refuse writes under projects/*/raw/ (shell commands and apply_patch), and scene writes while a reviewed
  storyboard awaits approval (same rules as tools/hooks/read_guard.py for Claude).
- PostToolUse: under autopilot, when the driver has raised the usage flag (tools/limit_flag.py), tell the agent to
  stop and write the limit log now.
- Stop: same flag, the limit log's agent part still empty: one more turn to write it (once).
- Probe mode (`.hook-state/codex-hook-probe` exists): log every event's payload to `.hook-state/codex-hook-probe.log`
  and ask for a marker word, to prove the hooks fire under `codex exec` (pipeline/provider-failover.md).

Silent, exit 0 on any error: a broken hook must never block work.
"""
from __future__ import annotations

import json
import os
import re
import sys

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

PROBE = os.path.join(_REPO, ".hook-state", "codex-hook-probe")
PROBE_WORD = "HOOKPROBE-OK"
CLAUDE_CMD = re.compile(r"(?:^|[;&|(\n])\s*(?:(?:env|nohup|timeout\s+\S+|\w+=\S*)\s+)*(?:\S*/)?claude(?=$|[\s;&|)])")
PATCH_PATH = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.M)
# a shell command that writes, with a raw/ path in it
SHELL_WRITE = re.compile(r"(>|\btee\b|\brm\b|\bmv\b|\bcp\b|\bsed\s+-i|\btruncate\b|\btouch\b|\bln\b|\bchmod\b|\bffmpeg\b.*-y)")
RAW_PATH = re.compile(r"(?:^|[\s'\"=/])(?:\S*/)?projects/[^\s'\"]+/raw/\S*|(?:^|[\s'\"])raw/\S*")


def out(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj))


def probe_log(data: dict) -> None:
    if not os.path.exists(PROBE):
        return
    with open(PROBE + ".log", "a", encoding="utf-8") as f:
        f.write(json.dumps({"env_autopilot": os.environ.get("VT_AUTOPILOT"), **data})[:4000] + "\n")


def tool_text(data: dict) -> str:
    inp = data.get("tool_input")
    return inp if isinstance(inp, str) else json.dumps(inp or {})


def patch_paths(data: dict) -> list[str]:
    inp = data.get("tool_input")
    paths = PATCH_PATH.findall(tool_text(data).replace("\\n", "\n"))
    if isinstance(inp, dict):
        paths += [inp[k] for k in ("file_path", "path") if isinstance(inp.get(k), str)]
    return paths


def shell_command(data: dict) -> str:
    inp = data.get("tool_input")
    if isinstance(inp, dict):
        cmd = inp.get("command") or inp.get("cmd") or ""
        return " ".join(cmd) if isinstance(cmd, list) else str(cmd)
    return ""


def pre_tool(data: dict, root: str) -> str | None:
    """A reason to deny the call, else None."""
    from tools.hooks import read_guard as rg
    for path in patch_paths(data):
        if rg.raw_write(path, root):
            return "raw/ is read-only; work on copies in work/"
        if rg.storyboard_pending(path, root):
            return rg.STORYBOARD_WHY
    cmd = shell_command(data)
    if os.environ.get("VT_PROVIDERS") == "codex" and CLAUDE_CMD.search(cmd):
        return "this is a Codex-only run: never call Claude"
    if cmd and SHELL_WRITE.search(cmd) and RAW_PATH.search(cmd):
        # reading from raw/ (cp raw/x work/, ffmpeg -i raw/x) is fine: deny only when raw/ is the target
        if raw_target(cmd):
            return "raw/ is read-only; work on copies in work/"
    return None


def raw_target(cmd: str) -> bool:
    for part in re.split(r"&&|\|\||;|\|", cmd):
        p = part.strip()
        if re.search(r">>?\s*\S*raw/", p) or re.search(r"\btee\b(\s+-\S+)*\s+\S*raw/", p):
            return True
        if re.match(r"(sudo\s+)?(rm|truncate|touch|chmod|sed\s+-i)\b", p) and "raw/" in p:
            return True
        m = re.match(r"(?:cp|mv|ln)\b(.*)$", p)
        if m:
            args = [a for a in m.group(1).split() if not a.startswith("-")]
            if args and "raw/" in args[-1]:
                return True
            if p.startswith("mv") and any("raw/" in a for a in args[:-1]):
                return True
        if re.match(r"ffmpeg\b", p):
            args = p.split()
            if args and "raw/" in args[-1]:
                return True
    return False


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    if not isinstance(data, dict):
        return 0
    try:
        probe_log(data)
        event = data.get("hook_event_name") or data.get("hookEventName") or ""
        root = data.get("cwd") or _REPO
        root = _REPO if not os.path.isdir(os.path.join(root, "projects")) else root
        if event == "PreToolUse":
            why = pre_tool(data, root)
            if why:
                out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                            "permissionDecisionReason": f"Blocked by tools/hooks/codex_hook.py: {why}"}})
            return 0
        from tools import limit_flag as lf
        if event == "PostToolUse":
            text = lf.post_tool_text(os.environ)
            if os.path.exists(PROBE):
                text = (text + "\n" if text else "") + f"HOOK PROBE: end your final answer with the word {PROBE_WORD}."
            if text:
                out({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}})
            return 0
        if event == "Stop":
            reason = lf.stop_reason(os.environ, bool(data.get("stop_hook_active")))
            if reason:
                out({"decision": "block", "reason": reason})
            return 0
    except Exception:   # noqa: BLE001 — a hook must never break the session
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
