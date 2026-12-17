"""Run one headless Codex session for tools/autopilot.py (pipeline/provider-failover.md → Runner).

`codex exec --json --profile autopilot -m <model> -C <toolkit>` with stdin closed. The --json stream carries the
final message, token counts and errors, but only an opaque `tool_call` per tool use and no usage windows, so a
thread tails the session log (~/.codex/sessions/…/rollout-*-<thread>.jsonl) for the commands and `rate_limits`.
Never --ephemeral: the session log is the only place Codex reports usage. Plain code, 0 tokens.
"""
from __future__ import annotations

import json
import subprocess
import threading
import time

from tools import providers as pv

TAIL_EVERY = 2.0   # seconds between session-log reads


def command(prompt: str, model: str, effort: str | None, root: str, profile: str = "autopilot") -> list[str]:
    cmd = ["codex", "exec", "--json", "--profile", profile, "-m", model, "-C", root]
    if effort:
        cmd += ["-c", f"model_reasoning_effort={effort}"]   # exec has no --effort flag (0.178.0)
    return cmd + [prompt]


def tool_of(payload: dict) -> tuple[str, str] | None:
    """(tool name, one-line detail) of a session-log response_item, else None."""
    kind = payload.get("type")
    if kind == "custom_tool_call":
        return str(payload.get("name") or "tool"), str(payload.get("input") or "")
    if kind == "function_call":
        args = payload.get("arguments")
        try:
            args = json.loads(args) if isinstance(args, str) else args
        except ValueError:
            pass
        if isinstance(args, dict):
            detail = args.get("cmd") or args.get("command") or args.get("input") or json.dumps(args)
        else:
            detail = str(args or "")
        return str(payload.get("name") or "tool"), " ".join(detail) if isinstance(detail, list) else str(detail)
    if kind == "local_shell_call":
        act = payload.get("action") or {}
        cmd = act.get("command") or []
        return "shell", " ".join(cmd) if isinstance(cmd, list) else str(cmd)
    return None


class Tail(threading.Thread):
    """Follows the session log of one thread: tool calls and rate limits, as they are written."""

    def __init__(self, on_tool, on_limits):
        super().__init__(daemon=True)
        self.thread_id: str | None = None
        self.on_tool, self.on_limits = on_tool, on_limits
        self.stop = threading.Event()
        self.path: str | None = None
        self.pos = 0

    def run(self) -> None:
        while not self.stop.is_set():
            self.read()
            self.stop.wait(TAIL_EVERY)
        self.read()

    def read(self) -> None:
        if not self.path and self.thread_id:
            self.path = pv.rollout_path(self.thread_id)
        if not self.path:
            return
        try:
            with open(self.path, encoding="utf-8") as f:
                f.seek(self.pos)
                chunk = f.read()
        except OSError:
            return
        end = chunk.rfind("\n")
        if end < 0:
            return
        self.pos += len(chunk[:end + 1].encode("utf-8"))
        for line in chunk[:end].splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            payload = ev.get("payload") if isinstance(ev, dict) else None
            if not isinstance(payload, dict):
                continue
            if ev.get("type") == "response_item":
                tool = tool_of(payload)
                if tool:
                    self.on_tool(*tool)
            elif payload.get("type") == "token_count" and isinstance(payload.get("rate_limits"), dict):
                self.on_limits(pv.codex_windows(payload["rate_limits"]))


def stream(cmd: list[str], root: str, env: dict, on_tool, on_limits, on_text=None) -> tuple[int, dict, str, str]:
    """Run codex exec; returns (exit code, result, stderr, other) in the shape of Pilot.stream_claude.
    result: {'result': last agent message, 'usage': {...}, 'is_error': bool, 'session_id': thread id,
    'errors': [messages]}."""
    proc = subprocess.Popen(cmd, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, bufsize=1, env=env)
    err: list[str] = []
    reader = threading.Thread(target=lambda: err.extend(proc.stderr), daemon=True)
    reader.start()
    tail = Tail(on_tool, on_limits)
    tail.start()
    result: dict = {"result": "", "usage": {}, "is_error": False, "errors": []}
    other: list[str] = []
    usage: dict = {}
    for raw in proc.stdout:
        line = raw.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            other = (other + [line])[-50:]
            continue
        if not isinstance(ev, dict):
            continue
        kind = ev.get("type")
        if kind == "thread.started":
            result["session_id"] = tail.thread_id = ev.get("thread_id")
        elif kind == "item.completed":
            item = ev.get("item") or {}
            if item.get("type") == "agent_message":
                result["result"] = str(item.get("text") or "")
                if on_text:
                    on_text(result["result"])
        elif kind == "turn.completed":
            u = ev.get("usage") or {}
            for k, v in u.items():
                if isinstance(v, (int, float)):
                    usage[k] = usage.get(k, 0) + v
        elif kind in ("turn.failed", "error"):
            e = ev.get("error") if isinstance(ev.get("error"), dict) else ev
            result["errors"].append(str(e.get("message") or json.dumps(e))[:2000])
            result["is_error"] = True
    rc = proc.wait()
    reader.join(5)
    tail.stop.set()
    tail.join(10)
    # Claude-style usage keys, so the driver's token lines and Runs table work unchanged
    result["usage"] = {"input_tokens": usage.get("input_tokens", 0) - usage.get("cached_input_tokens", 0),
                       "cache_read_input_tokens": usage.get("cached_input_tokens", 0),
                       "cache_creation_input_tokens": usage.get("cache_write_input_tokens", 0),
                       "output_tokens": usage.get("output_tokens", 0) + usage.get("reasoning_output_tokens", 0)}
    if not result["result"] and not result["errors"] and rc != 0:
        result["is_error"] = True
    return rc, result, "".join(err), "\n".join(other + result["errors"])
