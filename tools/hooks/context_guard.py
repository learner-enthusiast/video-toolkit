#!/usr/bin/env python3
"""PostToolUse + UserPromptSubmit hook: say so when the session's context has grown expensive.

Every API call re-sends the whole context, so a long session pays for it on each tool call
(pipeline/stages.md). At `warn_tokens` the session is told to finish the step and hand off; at
`handoff_tokens` to write the handoff now. Under tools/autopilot.py (VT_AUTOPILOT=1) the `autopilot` levels
apply and the message asks for the CONTINUE status line. It speaks once per level, then once per
`repeat_every_tokens`. It never blocks a tool call. Silent, exit 0 on any error.
"""
import json
import os
import sys

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TAIL_BYTES = 1 << 20


def context_tokens(transcript: str) -> int | None:
    """Prompt size of the latest main-session API call in the transcript."""
    with open(transcript, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - TAIL_BYTES))
        lines = f.read().split(b"\n")
    for raw in reversed(lines):
        if b'"assistant"' not in raw:
            continue
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if e.get("type") != "assistant" or e.get("isSidechain"):
            continue
        u = (e.get("message") or {}).get("usage") or {}
        n = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        if n:
            return n
    return None


def level(tokens: int, cfg: dict) -> int:
    """0 below the warning; then one step per `repeat_every_tokens` above it."""
    if tokens < cfg["warn_tokens"]:
        return 0
    return 1 + (tokens - cfg["warn_tokens"]) // cfg["repeat_every_tokens"]


def message(tokens: int, cfg: dict, autopilot: bool = False) -> str:
    size = f"Context is {tokens // 1000}k tokens and every call re-sends it."
    if autopilot:   # headless stage run: nobody can /clear; the driver starts the next run (pipeline/autopilot.md)
        now = "Now" if tokens >= cfg["handoff_tokens"] else "After the current step"
        return (f"{size} {now}: write the `### Handoff` block in log.md (pipeline/stages.md) and end this run with "
                "the status line CONTINUE. Start no new step, render or vision-qa run first.")
    if tokens >= cfg["handoff_tokens"]:
        return (f"{size} HAND OFF NOW: finish only the running command, write the `### Handoff` block in log.md "
                "(pipeline/stages.md), then tell me to /clear and continue in a new session. Start no new step, "
                "render or vision-qa run unless I say to carry on.")
    return (f"{size} Finish the current step, then write the `### Handoff` block (pipeline/stages.md) and tell me "
            "to /clear before the next step or stage.")


def run(data: dict, root: str) -> str | None:
    if data.get("agent_id"):  # a subagent's tool call: the transcript is the main session's
        return None
    with open(os.path.join(root, "config", "context.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    autopilot = bool(os.environ.get("VT_AUTOPILOT")) and isinstance(cfg.get("autopilot"), dict)
    if autopilot:
        cfg = {**cfg, **cfg["autopilot"]}
    tokens = context_tokens(data.get("transcript_path") or "")
    if tokens is None:
        return None
    now = level(tokens, cfg)
    state = os.path.join(root, ".hook-state", f"{data.get('session_id') or 'nosession'}.context")
    try:
        with open(state) as f:
            said = int(f.read())
    except (OSError, ValueError):
        said = 0
    if now != said:  # a lower level means a /compact: start over
        os.makedirs(os.path.dirname(state), exist_ok=True)
        with open(state, "w") as f:
            f.write(str(now))
    return message(tokens, cfg, autopilot) if now > said else None


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
        text = run(data, os.environ.get("CLAUDE_PROJECT_DIR") or _REPO)
        if text:
            json.dump({"hookSpecificOutput": {"hookEventName": data.get("hook_event_name") or "PostToolUse",
                                              "additionalContext": text}}, sys.stdout)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
