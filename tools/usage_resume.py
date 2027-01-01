#!/usr/bin/env python3
"""Wait for a usage-limit reset, then continue in a fresh `claude -p` run from a short note (pipeline/usage-resume.md).

Started detached by tools/hooks/usage_checkpoint.py. Plain code while it waits (0 tokens). It does nothing when
the session came back to life (its transcript changed after the note), when an autopilot driver is running, or
when the note is gone. The run gets the note, never the old conversation.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from tools import usage_limit as ul  # noqa: E402

LIMIT = re.compile(r"usage limit|rate limit|limit reached|hit your (?:[\w-]+ )?limit|\b429\b|overloaded", re.I)
PROMPT = ("You are a fresh run that continues work stopped by a usage limit. Nobody is watching: never ask; decide, "
          "log and go on. The note below is all you are given of the old session. Check the files and `log.md` it "
          "names before redoing anything. If the work is already finished, say so and stop.\n\n")


def alive_driver(root: str) -> bool:
    """True when an autopilot driver is running (it handles limits itself)."""
    for path in glob.glob(os.path.join(root, "projects", "*", "work", "autopilot", "live.json")) + \
            glob.glob(os.path.join(root, "projects", "*", "*", "work", "autopilot", "live.json")):
        try:
            with open(path, encoding="utf-8") as f:
                pid = int(json.load(f).get("pid") or 0)
            if pid:
                os.kill(pid, 0)
                return True
        except (OSError, ValueError, TypeError):
            continue
    return False


def skip_reason(note: str, transcript: str, root: str, armed_at: float) -> str | None:
    if not os.path.isfile(note):
        return "the note is gone"
    if transcript and os.path.isfile(transcript) and os.path.getmtime(transcript) > armed_at + 5:
        return "the session was used again"
    if alive_driver(root):
        return "an autopilot driver is running"
    return None


def wait_until(epoch: float, sleep=time.sleep) -> None:
    while (left := epoch - time.time()) > 0:
        sleep(min(60, left))   # short naps: a suspended machine re-reads the clock when it wakes


def offline_work(root: str, note: str, transcript: str, armed_at: float) -> None:
    """Before the wait: the current project's work that needs no AI (pipeline/offline-work.md)."""
    if skip_reason(note, transcript, root, armed_at) or not ul.config(root).get("offline_work", True):
        return
    try:
        with open(os.path.join(root, ".current-project"), encoding="utf-8") as f:
            project = f.read().strip()
    except OSError:
        return
    if project and os.path.isdir(os.path.join(root, project)):
        print(f"usage_resume: offline work for {project}", flush=True)
        subprocess.run([sys.executable, os.path.join(root, "tools", "autopilot.py"), project, "--offline"], cwd=root)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--note", required=True)
    ap.add_argument("--at", type=int, default=0, help="reset time (epoch seconds); 0 = unknown")
    ap.add_argument("--transcript", default="")
    ap.add_argument("--cwd", default=ROOT)
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    cfg = ul.config(args.root)
    armed_at = time.time()
    if not args.dry_run:
        offline_work(args.root, args.note, args.transcript, armed_at)
    for attempt in range(1, cfg["resume_attempts"] + 1):
        wait_until(armed_at + ul.wait_seconds(args.at or None, cfg["resume_grace_s"], armed_at)
                   if attempt == 1 else time.time() + ul.wait_seconds(None, 0))
        why = skip_reason(args.note, args.transcript, args.root, armed_at)
        if why:
            print(f"usage_resume: skipped, {why}", flush=True)
            return 0
        with open(args.note, encoding="utf-8") as f:
            prompt = PROMPT + f.read()
        cmd = ["claude", "-p", prompt, "--model", "sonnet", "--permission-mode", "acceptEdits"]
        if args.dry_run:
            print(" ".join(cmd[:2]) + f" … ({len(prompt)} chars)")
            return 0
        print(f"usage_resume: attempt {attempt}, {time.strftime('%H:%M')}", flush=True)
        proc = subprocess.run(cmd, cwd=args.cwd, capture_output=True, text=True, env=dict(os.environ, VT_USAGE_RESUME="1"))
        print(proc.stdout[-4000:], flush=True)
        if proc.returncode == 0 and not LIMIT.search(proc.stdout[-500:] + proc.stderr):
            os.replace(args.note, args.note + ".done")
            return 0
        print(f"usage_resume: attempt {attempt} ended with exit {proc.returncode}: {proc.stderr[-300:]}", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
