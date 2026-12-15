#!/usr/bin/env python3
"""Machine-readable project state (mirror of log). log.md is authoritative."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)
from tools.project_log_lock import project_log_lock  # noqa: E402

APPROVAL_STATUSES = ("approved", "rejected", "pending")

SCHEMA_VERSION = 1
STAGES = ("prep", "cut", "compose", "deliver")
APPROVALS = ("script", "rough_cut", "storyboard", "stills", "final")
APPROVAL_LINE = re.compile(r"^\*\*Approval:\*\*\s*(.+)$", re.M | re.I)
APPROVAL_KV = re.compile(r"(\w+)=(approved|rejected|pending)", re.I)


def state_path(project: str) -> str:
    return os.path.join(project, "project-state.json")


def log_path(project: str) -> str:
    return os.path.join(project, "log.md")


def default_state(project: str) -> dict:
    name = project.rstrip("/").split("/")[-1]
    return {
        "schema_version": SCHEMA_VERSION,
        "project": name,
        "project_path": project,
        "stage": "prep",
        "status": "not_started",
        "master_language": "en",
        "language": "en",
        "twin_of": None,
        "approvals": {k: False for k in APPROVALS},
        "approval_evidence": {k: "none" for k in APPROVALS},
        "artifacts": {
            "transcript": "pending",
            "edl": "pending",
            "storyboard": "pending",
            "composition": "pending",
            "final_qa": "pending",
        },
        "open_issues": [],
        "next_actions": ["Run Stage 1 · Prep per pipeline/stages.md"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def load_state(project: str) -> dict:
    p = state_path(project)
    if not os.path.isfile(p):
        return default_state(project)
    with open(p) as f:
        st = json.load(f)
    st.setdefault("approval_evidence", {k: "none" for k in APPROVALS})
    return st


def validate_state_structure(st) -> str | None:
    if not isinstance(st, dict):
        return "INVALID_STATE_SCHEMA"
    if st.get("schema_version") != SCHEMA_VERSION:
        return "INVALID_STATE_SCHEMA"
    approvals = st.get("approvals")
    if not isinstance(approvals, dict):
        return "INVALID_STATE_SCHEMA"
    for k in APPROVALS:
        if k not in approvals or not isinstance(approvals[k], bool):
            return "INVALID_STATE_SCHEMA"
    stage = st.get("stage")
    if stage is not None and stage not in STAGES:
        return "INVALID_STATE_SCHEMA"
    return None


def quarantine_state_file(project: str) -> None:
    p = state_path(project)
    if not os.path.isfile(p):
        return
    base = p + ".corrupt"
    target = base
    n = 0
    while os.path.isfile(target):
        n += 1
        target = f"{base}-{n}"
    try:
        os.replace(p, target)
    except OSError:
        pass


def try_load_state(project: str) -> tuple[dict | None, str | None]:
    """Return (state, error_code) — error_code set when JSON is unreadable."""
    p = state_path(project)
    if not os.path.isfile(p):
        return None, "NO_STATE"
    try:
        with open(p) as f:
            st = json.load(f)
    except json.JSONDecodeError:
        return None, "INVALID_STATE_JSON"
    except OSError:
        return None, "INVALID_STATE_JSON"
    schema_err = validate_state_structure(st)
    if schema_err:
        return None, schema_err
    return st, None


def save_state(project: str, state: dict) -> None:
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    state["schema_version"] = SCHEMA_VERSION
    p = state_path(project)
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p) or ".", prefix=".state-")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(state, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    except Exception:
        if os.path.isfile(tmp):
            os.remove(tmp)
        raise


def parse_approvals_from_log(text: str) -> dict[str, dict]:
    """Latest approval line per key: {name: {value, line_index, raw}}."""
    found: dict[str, dict] = {}
    for m in APPROVAL_LINE.finditer(text):
        line_no = text[: m.start()].count("\n") + 1
        for kv in APPROVAL_KV.finditer(m.group(1)):
            key = kv.group(1).lower()
            if key not in APPROVALS:
                continue
            found[key] = {
                "value": kv.group(2).lower(),
                "line": line_no,
                "raw": m.group(0).strip(),
            }
    return found


def authoritative_approvals(project: str) -> dict:
    lp = log_path(project)
    if not os.path.isfile(lp):
        return {
            "source": "missing_log",
            "approvals": {k: {"approved": False, "evidence": "missing_log"} for k in APPROVALS},
        }
    with open(lp) as f:
        text = f.read()
    parsed = parse_approvals_from_log(text)
    out = {}
    for k in APPROVALS:
        if k in parsed:
            out[k] = {
                "approved": parsed[k]["value"] == "approved",
                "evidence": parsed[k]["raw"],
                "line": parsed[k]["line"],
                "status": parsed[k]["value"],
            }
        else:
            out[k] = {"approved": False, "evidence": "none", "status": "unverified"}
    return {"source": "log.md", "approvals": out, "parsed_lines": len(parsed)}


def reconcile(project: str) -> dict:
    """Compare log approvals to project-state.json."""
    auth = authoritative_approvals(project)
    state, err = try_load_state(project)
    if err or state is None:
        state = default_state(project)
    st_ap = state.get("approvals") or {}
    issues = []
    for k in APPROVALS:
        log_ok = auth["approvals"][k]["approved"]
        st_ok = bool(st_ap.get(k))
        if log_ok != st_ok:
            issues.append(
                {
                    "code": "STATE_OUT_OF_SYNC",
                    "approval": k,
                    "log": log_ok,
                    "state": st_ok,
                    "log_evidence": auth["approvals"][k].get("evidence"),
                }
            )
    return {"authoritative": auth, "state_file": st_ap, "issues": issues}


def parse_last_handoff(log_file: str) -> dict | None:
    if not os.path.isfile(log_file):
        return None
    with open(log_file) as f:
        text = f.read()
    parts = re.split(r"(?=^### Handoff:)", text, flags=re.M)
    if len(parts) < 2:
        return None
    block = parts[-1].strip()
    info: dict = {"raw": block}
    for key, pat in [
        ("stage_line", r"^### Handoff:\s*(.+)$"),
        ("decisions", r"^\*\*Decisions:\*\*\s*(.+)$"),
        ("rejected", r"^\*\*Rejected:\*\*\s*(.+)$"),
        ("open_issues", r"^\*\*Open issues:\*\*\s*(.+)$"),
        ("files", r"^\*\*Files:\*\*\s*(.+)$"),
        ("next", r"^\*\*Next:\*\*\s*(.+)$"),
    ]:
        m = re.search(pat, block, re.M)
        if m:
            info[key] = m.group(1).strip()
    return info


def sync_stage_from_state_file(state: dict, project: str) -> str:
    """Current stage for hook attribution — from mirror when valid."""
    st, err = try_load_state(project)
    if not err and st and st.get("stage") in STAGES:
        return st["stage"]
    if state.get("stage") in STAGES:
        return state["stage"]
    return "unknown"


def _rebuild_state_from_log(project: str, *, base: dict | None = None) -> dict:
    """Rebuild mirror fields from authoritative log.md (does not persist)."""
    state = dict(base) if base else default_state(project)
    if "approval_evidence" not in state:
        state["approval_evidence"] = {k: "none" for k in APPROVALS}
    handoff = parse_last_handoff(log_path(project))
    auth = authoritative_approvals(project)
    for k in APPROVALS:
        ev = auth["approvals"][k]
        state["approvals"][k] = ev["approved"]
        state["approval_evidence"][k] = ev.get("evidence", "none")
    if handoff:
        line = handoff.get("stage_line", "")
        m = re.search(r"(\d)\s*·\s*(\w+)", line)
        if m:
            stage_map = {"1": "prep", "2": "cut", "3": "compose", "4": "deliver"}
            state["stage"] = stage_map.get(m.group(1), state["stage"])
        if handoff.get("open_issues"):
            state["open_issues"] = [
                s.strip() for s in re.split(r"·", handoff["open_issues"]) if s.strip()
            ]
        if handoff.get("next"):
            state["next_actions"] = [handoff["next"]]
        state["status"] = "in_progress"
    if os.path.isfile(log_path(project)) and not (state.get("music") and state.get("composition")):
        with open(log_path(project)) as f:
            text = f.read()
        if not state.get("music") and music_from_log(text):
            state["music"] = music_from_log(text)
        if not state.get("composition") and composition_from_log(text):
            state["composition"] = composition_from_log(text)
    return state


def _sync_handoff_body(project: str) -> dict:
    state, err = try_load_state(project)
    if err or state is None:
        if err in ("INVALID_STATE_JSON", "INVALID_STATE_SCHEMA") and os.path.isfile(state_path(project)):
            quarantine_state_file(project)
        state = _rebuild_state_from_log(project)
    elif state.get("schema_version") != SCHEMA_VERSION:
        preserved = {k: state[k] for k in ("project", "project_path", "master_language", "language", "twin_of", "music", "composition")
                     if k in state}
        state = _rebuild_state_from_log(project, base=default_state(project))
        state.update(preserved)
    else:
        state = _rebuild_state_from_log(project, base=state)
    save_state(project, state)
    return state


def music_from_log(text: str) -> dict | None:
    """The latest `**Music bed:** <id|none> (<mode>)` line, for a state file rebuilt from the log."""
    found = re.findall(r"^\*\*Music bed:\*\* (\S+) \(([\w-]+)\)\s*$", text, re.M)
    if not found:
        return None
    track, mode = found[-1]
    return {"id": None if track == "none" else track, "mode": mode}


def composition_from_log(text: str) -> dict | None:
    """The latest `**Composition:** <remotion> · <out>` line (folders relative to the project)."""
    found = re.findall(r"^\*\*Composition:\*\* (\S+) · (\S+)\s*$", text, re.M)
    return {"remotion": found[-1][0], "out": found[-1][1]} if found else None


def sync_handoff(project: str) -> dict:
    with project_log_lock(project):
        return _sync_handoff_body(project)


def cmd_init(args):
    with project_log_lock(args.project):
        st, err = try_load_state(args.project)
        if err == "NO_STATE":
            save_state(args.project, default_state(args.project))
            print(
                json.dumps(
                    {"status": "created", "path": state_path(args.project)},
                    indent=2,
                )
            )
            return
        if err in ("INVALID_STATE_JSON", "INVALID_STATE_SCHEMA"):
            print(
                json.dumps(
                    {
                        "status": "refused",
                        "error": err,
                        "recovery": "vt-python tools/project_state.py sync-handoff",
                        "path": state_path(args.project),
                    },
                    indent=2,
                )
            )
            sys.exit(1)
        if err:
            print(json.dumps({"status": "refused", "error": err}, indent=2))
            sys.exit(1)
        print(
            json.dumps(
                {
                    "status": "already_initialized",
                    "path": state_path(args.project),
                    "stage": st.get("stage"),
                },
                indent=2,
            )
        )


def cmd_show(args):
    st, err = try_load_state(args.project)
    if err == "NO_STATE":
        print(json.dumps({"error": err, "recovery": "vt-python tools/project_state.py init", "state": None}, indent=2))
        sys.exit(1)
    if err:
        print(
            json.dumps(
                {
                    "error": err,
                    "recovery": "vt-python tools/project_state.py sync-handoff",
                    "state": None,
                    "note": "log.md approvals remain authoritative",
                },
                indent=2,
            )
        )
        sys.exit(1)
    print(json.dumps(st, indent=2))


def cmd_set_stage(args):
    with project_log_lock(args.project):
        state, err = try_load_state(args.project)
        if err or state is None:
            if err in ("INVALID_STATE_JSON", "INVALID_STATE_SCHEMA") and os.path.isfile(state_path(args.project)):
                quarantine_state_file(args.project)
            state = _rebuild_state_from_log(args.project)
        state["stage"] = args.stage
        state["status"] = "in_progress"
        save_state(args.project, state)


def append_log_line(project: str, line: str) -> None:
    lp = log_path(project)
    os.makedirs(os.path.dirname(lp) or ".", exist_ok=True)
    lead = ""
    if os.path.isfile(lp) and os.path.getsize(lp):
        with open(lp, "rb") as f:
            if not f.read().endswith(b"\n"):
                lead = "\n"
    with open(lp, "a") as f:
        f.write(f"{lead}{line}\n")


def cmd_record_final_qa(args):
    """The fresh final QA result, in log.md (tools/twin/gate.py reads it)."""
    if not os.path.isfile(log_path(args.project)):
        sys.exit("log.md missing; create the project first")
    with project_log_lock(args.project):
        append_log_line(args.project, f"**Final QA:** {args.result}")
    print(log_path(args.project))


def cmd_set_music(args):
    """My reply after an audition ("music 2"), or a track id, or none."""
    from tools.music import library, pick
    choice = args.choice.strip()
    if choice.isdigit():
        report = os.path.join(args.project, "out", "music-audition", "audition.json")
        if not os.path.isfile(report):
            sys.exit("no audition report: run tools/music/audition.py, or name a track id")
        with open(report) as f:
            entry = next((t for t in json.load(f)["tracks"] if t["n"] == int(choice)), None)
        if entry is None or entry["status"] != "ok":
            sys.exit(f"audition {choice}: " + ("no such number" if entry is None else f"rejected ({entry['reason']})"))
        choice = entry["id"]
    track = None if choice.lower() == "none" else library.find(choice)["id"]
    pick.record(args.project, {"id": track, "mode": "chosen"})
    print(f"music: {track or 'no bed'}")


def cmd_set_composition(args):
    """Which English composition a Hindi twin follows (e.g. a v2 re-compose): its Remotion folder and out folder."""
    remotion, out = (os.path.normpath(p) for p in (args.remotion, args.out))
    for label, rel in (("remotion", remotion), ("out", out)):
        if os.path.isabs(rel) or rel.startswith(".."):
            sys.exit(f"set-composition: {label} must be a folder inside the project, got {rel}")
    if not os.path.isdir(os.path.join(args.project, remotion, "src")):
        sys.exit(f"set-composition: no {os.path.join(args.project, remotion, 'src')}")
    if not os.path.isdir(os.path.join(args.project, out)):
        sys.exit(f"set-composition: no folder {os.path.join(args.project, out)}")
    with project_log_lock(args.project):
        state, err = try_load_state(args.project)
        if err == "NO_STATE":
            state = default_state(args.project)
        elif err:
            sys.exit(f"{args.project}: project-state.json unreadable ({err}); run sync-handoff")
        state["composition"] = {"remotion": remotion, "out": out}
        save_state(args.project, state)
        append_log_line(args.project, f"**Composition:** {remotion} · {out}")
    print(f"composition: {remotion} · {out}")


def cmd_record_approval(args):
    status = args.status.lower()
    if status not in APPROVAL_STATUSES:
        sys.exit(f"status must be one of: {', '.join(APPROVAL_STATUSES)}")
    if not os.path.isfile(log_path(args.project)):
        sys.exit("log.md missing; create the project first")
    sync_warning = None
    with project_log_lock(args.project):
        note = f" ({args.note.strip()})" if getattr(args, "note", None) else ""
        append_log_line(args.project, f"**Approval:** {args.name}={status}{note}")
        try:
            _sync_handoff_body(args.project)
        except Exception as exc:
            sync_warning = str(exc)
    print(log_path(args.project))
    if sync_warning:
        sys.stderr.write(
            f"warning: approval recorded in log.md but project-state.json sync failed: {sync_warning}\n"
        )
        sys.exit(1)


def cmd_set_approval(args):
    sys.stderr.write(
        "set-approval is deprecated: approvals must be recorded in log.md.\n"
        "Use: vt-python tools/project_state.py record-approval "
        f"{args.project} {args.name} approved|rejected|pending\n"
    )
    sys.exit(2)


def cmd_sync(args):
    print(json.dumps(sync_handoff(args.project), indent=2))


def cmd_reconcile(args):
    print(json.dumps(reconcile(args.project), indent=2))


def main():
    p = argparse.ArgumentParser(description="Project state for video-toolkit")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_proj(name, func):
        s = sub.add_parser(name)
        s.add_argument("project")
        s.set_defaults(func=func)

    add_proj("init", cmd_init)
    add_proj("show", cmd_show)
    add_proj("sync-handoff", cmd_sync)
    add_proj("reconcile", cmd_reconcile)

    s = sub.add_parser("set-stage")
    s.add_argument("project")
    s.add_argument("stage", choices=STAGES)
    s.set_defaults(func=cmd_set_stage)

    s = sub.add_parser("set-approval")
    s.add_argument("project")
    s.add_argument("name", choices=APPROVALS)
    s.add_argument("value")
    s.set_defaults(func=cmd_set_approval)

    s = sub.add_parser("record-final-qa", help="after the fresh --thorough vision QA")
    s.add_argument("project")
    s.add_argument("result", choices=("pass", "fail"))
    s.set_defaults(func=cmd_record_final_qa)

    s = sub.add_parser("set-music", help="my audition choice: a number, a track id or none")
    s.add_argument("project")
    s.add_argument("choice")
    s.set_defaults(func=cmd_set_music)

    s = sub.add_parser("set-composition", help="the folders a Hindi twin follows: Remotion code and out/ (default work/remotion, out)")
    s.add_argument("project")
    s.add_argument("remotion")
    s.add_argument("out")
    s.set_defaults(func=cmd_set_composition)

    s = sub.add_parser("record-approval")
    s.add_argument("project")
    s.add_argument("name", choices=APPROVALS)
    s.add_argument("status", choices=APPROVAL_STATUSES)
    s.add_argument("--note", help='basis, e.g. "auto-approved (match 0.94)" (autopilot)')
    s.set_defaults(func=cmd_record_approval)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()