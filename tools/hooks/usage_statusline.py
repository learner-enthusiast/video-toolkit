#!/usr/bin/env python3
"""Status line command: save the 5-hour / weekly utilization where the hooks can read it (pipeline/usage-resume.md).

Claude Code runs it with the status line JSON on stdin and shows what it prints. 0 tokens. Silent on any error.
"""
import json
import os
import sys

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from tools import usage_limit as ul  # noqa: E402


def line(windows: dict) -> str:
    return " · ".join(f"{label} {windows[name]['util']:.0%}" for name, label in (("five_hour", "5h"), ("seven_day", "7d"))
                      if name in windows)


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
        root = os.environ.get("CLAUDE_PROJECT_DIR") or _REPO
        windows = ul.windows_from_statusline(data)
        ul.save_snapshot(windows, "statusline", root)
        print(line(windows))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
