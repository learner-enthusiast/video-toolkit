#!/usr/bin/env python3
"""What autopilot can still do while the AI is at its usage limit (pipeline/offline-work.md). Finds the work; the
driver (tools/autopilot.py) runs it. No model calls."""
from __future__ import annotations

import glob
import hashlib
import os
import re

from tools import project_state as pst

VIDEO = (".mp4", ".mov", ".mkv", ".webm")
AI_CALL = re.compile(r"(?:^|[|;&]\s*)(?:claude|codex|copilot|cursor-agent)\s|codex_subagent", re.M)
RENDER = re.compile(r"render_chain|renderStill|renderMedia|remotion\b[^\n]*\b(?:render|still)\b|motion_(?:test|strip)")


def unprepped(root: str) -> list[str]:
    """Projects (root-relative) that have a recording and an editing prompt and were never started."""
    found = []
    for pattern in ("projects/*/editing-prompt.md", "projects/*/*/editing-prompt.md"):
        for prompt in sorted(glob.glob(os.path.join(root, pattern))):
            project = os.path.dirname(prompt)
            raw = os.path.join(project, "raw")
            if not os.path.isdir(raw) or not any(n.lower().endswith(VIDEO) for n in os.listdir(raw)):
                continue
            if os.path.isdir(os.path.join(project, "work", "transcripts")):
                continue
            if os.path.isfile(pst.state_path(project)):
                st, err = pst.try_load_state(project)
                ap = (st or {}).get("autopilot") or {}
                if err or st.get("status") not in (None, "not_started") or ap.get("done") or "prep_py" in ap:
                    continue
            found.append(os.path.relpath(project, root))
    return found


def _lines(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return "\n".join(x for x in f.read().splitlines() if x.strip() and not x.lstrip().startswith("#"))


def sha(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]   # the driver's batch hash


def ready_batches(project: str, known: dict, since: float) -> tuple[list[str], list[str]]:
    """(batch files written since `since` that nothing has run, "name: why" of the ones held back)."""
    ready, held = [], []
    approved = None
    for path in sorted(glob.glob(os.path.join(project, "work", "jobs", "*.batch")), key=os.path.getmtime):
        path = os.path.abspath(path)
        written = os.path.getmtime(path)
        if written < since or known.get(path, {}).get("sha") == sha(path):
            continue
        body, jobs = _lines(path), os.path.dirname(path)
        ids = [x.split("|")[0].strip() for x in body.splitlines()]
        statuses = [os.path.join(jobs, i + ".status") for i in ids]
        if not ids or any(os.path.isfile(s) and os.path.getmtime(s) >= written for s in statuses):
            continue   # empty, or the session ran it itself
        why = None
        if AI_CALL.search(body):
            why = "calls an AI tool"
        elif RENDER.search(body):
            approved = approved or pst.authoritative_approvals(project)["approvals"]
            if not approved["storyboard"]["approved"]:
                why = "renders, and the storyboard is not approved"
            elif "render_chain" in body and not approved["stills"]["approved"]:
                why = "final render, and the motion tests are not approved"
        (held.append(f"{os.path.basename(path)}: {why}") if why else ready.append(path))
    return ready, held


def changed_after(project: str, t: float) -> bool:
    """A composition source or config changed after `t`: an offline batch result is stale."""
    for top in ("work/remotion/src", "work/config"):
        for folder, _, names in os.walk(os.path.join(project, top)):
            if any(os.path.getmtime(os.path.join(folder, n)) > t for n in names):
                return True
    return False
