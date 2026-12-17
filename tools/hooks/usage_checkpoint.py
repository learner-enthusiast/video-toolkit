#!/usr/bin/env python3
"""PostToolUse + Stop hook: near the usage limit, write a short resume note and arm a restart (pipeline/usage-resume.md).

Reads the snapshot tools/hooks/usage_statusline.py saved. At 98 % of the 5-hour window or 99 % of the weekly one
(config/usage_limit.json) it writes `.hook-state/resume/<session>.md` (last prompt, last tool calls, project and
handoff pointer) and starts tools/usage_resume.py detached, which waits for the reset and continues in a FRESH
`claude -p` run from that note. Once per window and session. Under tools/autopilot.py the driver does this itself.
0 tokens, never blocks a tool call. Silent, exit 0 on any error.
"""
import json
import os
import subprocess
import sys

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from tools import usage_limit as ul  # noqa: E402
from tools.hooks import projlog, session_brief  # noqa: E402


def handoff_pointer(root: str, rel: str | None) -> str | None:
    if not rel or not projlog.is_project(root, rel):
        return None
    try:
        with open(os.path.join(root, rel, "log.md"), encoding="utf-8") as f:
            found = session_brief.latest_handoff(f.read())
    except OSError:
        return None
    return f"## Project\n`{rel}`" + (f": read the latest `### Handoff` at `{rel}/log.md` line {found[0]}." if found else ".")


def arm(root: str, data: dict, hit: dict, cfg: dict, spawn=subprocess.Popen) -> str | None:
    """Write the note and start the waiting restart. Returns the note path, None when already armed."""
    sid = data.get("session_id") or "nosession"
    folder = os.path.join(ul.state_dir(root), "resume")
    marker = os.path.join(folder, f"{sid}.{hit['resets'] or 'x'}.armed")
    if os.path.exists(marker):
        return None
    prompt, calls = ul.transcript_summary(data.get("transcript_path") or "")
    rel, _ = projlog.read_current_project(root)
    note = ul.build_note("interactive session", hit, f"The user's last request: {prompt or '(unknown)'}", calls,
                         [handoff_pointer(root, rel) or ""])
    path = os.path.join(folder, f"{sid}.md")
    ul.write_note(path, note)
    with open(marker, "w", encoding="utf-8") as f:
        f.write(ul.clock(hit["resets"]))
    cmd = [sys.executable, os.path.join(_REPO, "tools", "usage_resume.py"), "--note", path, "--at", str(hit["resets"] or 0),
           "--transcript", data.get("transcript_path") or "", "--cwd", data.get("cwd") or root, "--root", root]
    out = open(os.path.join(folder, f"{sid}.out"), "a", encoding="utf-8")
    spawn(cmd, cwd=root, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
    return path


def run(data: dict, root: str, spawn=subprocess.Popen) -> str | None:
    if data.get("agent_id") or os.environ.get("VT_AUTOPILOT") or os.environ.get("VT_USAGE_RESUME"):
        return None   # a subagent; an autopilot run (its driver handles limits); the restarted run itself
    cfg = ul.config(root)
    hit = ul.over(ul.load_snapshot(cfg, root), cfg)
    return arm(root, data, hit, cfg, spawn) if hit else None


def autopilot(data: dict, env=os.environ) -> dict | None:
    """Under tools/autopilot.py (pipeline/provider-failover.md): the driver's usage flag → stop and write the limit
    log (PostToolUse: extra context; Stop: one more turn, once). StopFailure (rate limit): record it for the driver."""
    from tools import limit_flag as lf
    event = data.get("hook_event_name")
    if event == "StopFailure":
        path = env.get("VT_LIMIT_FLAG")
        if env.get("VT_AUTOPILOT") and path:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".stopfailure", "w", encoding="utf-8") as f:
                json.dump(data, f)
        return None
    if event == "PostToolUse":
        text = lf.post_tool_text(env)
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}} if text else None
    if event == "Stop":
        reason = lf.stop_reason(env, bool(data.get("stop_hook_active")))
        return {"decision": "block", "reason": reason} if reason else None
    return None


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
        if os.environ.get("VT_AUTOPILOT"):
            out = autopilot(data)
            if out:
                sys.stdout.write(json.dumps(out))
            return 0
        run(data, os.environ.get("CLAUDE_PROJECT_DIR") or _REPO)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
