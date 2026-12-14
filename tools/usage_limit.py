"""Usage-limit checkpoint: read the 5-hour / weekly utilization, write a short resume note (pipeline/usage-resume.md).

Plain code, 0 tokens. Two sources, both already produced by Claude Code:
- the `rate_limit_event` of `claude -p --output-format stream-json` (autopilot reads it),
- the status line JSON (`rate_limits.five_hour|seven_day`), which tools/hooks/usage_statusline.py saves.
Both end in one snapshot file, `.hook-state/usage.json`, that the hooks read.
"""
from __future__ import annotations

import json
import os
import re
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NAMES = ("five_hour", "seven_day")
NOTE_MAX = 3000


def config(root: str = ROOT) -> dict:
    with open(os.path.join(root, "config", "usage_limit.json"), encoding="utf-8") as f:
        return json.load(f)


def _frac(value) -> float | None:
    """The stream's utilization: a 0-1 fraction (checked live; the SDK docs say 0.0 to 1.0)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _epoch(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value / 1000) if value > 1e11 else int(value)
    if isinstance(value, str):
        if value.isdigit():
            return _epoch(int(value))
        try:
            from datetime import datetime
            return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
        except ValueError:
            return None
    return None


def windows_from_event(ev: dict) -> dict[str, dict]:
    """{'five_hour': {'util': 0.63, 'resets': epoch}, …} from a stream-json `rate_limit_event`."""
    info = ev.get("rate_limit_info") if isinstance(ev, dict) else None
    out: dict[str, dict] = {}
    if not isinstance(info, dict):
        return out
    win = info.get("unifiedWindows") if isinstance(info.get("unifiedWindows"), dict) else {}
    for name in NAMES:
        w = win.get(name)
        if isinstance(w, dict) and _frac(w.get("utilization")) is not None:
            out[name] = {"util": _frac(w["utilization"]), "resets": _epoch(w.get("resetsAt"))}
    kind = info.get("rateLimitType")
    if kind in NAMES and kind not in out and _frac(info.get("utilization")) is not None:
        out[kind] = {"util": _frac(info["utilization"]), "resets": _epoch(info.get("resetsAt"))}
    if info.get("status") not in (None, "allowed", "allowed_warning") and kind in NAMES:
        # the limit is hit: whatever the numbers say, this window is full until it resets
        out[kind] = {"util": 1.0, "resets": _epoch(info.get("resetsAt")) or out.get(kind, {}).get("resets")}
    return out


def windows_from_statusline(data: dict) -> dict[str, dict]:
    """The same dict from the status line JSON (`rate_limits.five_hour.used_percentage`, `resets_at`)."""
    rl = data.get("rate_limits") if isinstance(data, dict) else None
    out: dict[str, dict] = {}
    for name in NAMES:
        w = rl.get(name) if isinstance(rl, dict) else None
        pct = w.get("used_percentage") if isinstance(w, dict) else None
        if isinstance(pct, (int, float)) and not isinstance(pct, bool):   # always percent: 1 means 1 %, not 100 %
            out[name] = {"util": pct / 100, "resets": _epoch(w.get("resets_at"))}
    return out


def over(windows: dict[str, dict], cfg: dict, now: float | None = None) -> dict | None:
    """The window at or past its threshold and not yet reset: {'name', 'util', 'resets'}; the latest reset wins."""
    now = time.time() if now is None else now
    hit = []
    for name in NAMES:
        w = windows.get(name)
        if not w or w.get("util") is None or w["util"] < cfg[name]:
            continue
        if w.get("resets") is not None and w["resets"] <= now:
            continue   # an old reading: that window has reset since
        hit.append({"name": name, "util": w["util"], "resets": w.get("resets")})
    return max(hit, key=lambda h: h["resets"] or 0) if hit else None


def wait_seconds(resets: int | None, grace: int, now: float | None = None) -> int:
    """Seconds until the reset plus a grace; none known: 30 min."""
    now = time.time() if now is None else now
    return max(60, int(resets - now) + grace) if resets else 1800


# ---------- the snapshot the hooks share ----------

def state_dir(root: str = ROOT) -> str:
    return os.path.join(root, ".hook-state")


def save_snapshot(windows: dict, source: str, root: str = ROOT) -> None:
    if not windows:
        return
    os.makedirs(state_dir(root), exist_ok=True)
    path = os.path.join(state_dir(root), "usage.json")
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"updated": time.time(), "source": source, "windows": windows}, f)
    os.replace(tmp, path)


def load_snapshot(cfg: dict, root: str = ROOT, now: float | None = None) -> dict:
    """The saved windows, or {} when missing or older than snapshot_max_age_s."""
    now = time.time() if now is None else now
    try:
        with open(os.path.join(state_dir(root), "usage.json"), encoding="utf-8") as f:
            snap = json.load(f)
        if now - float(snap["updated"]) > cfg["snapshot_max_age_s"]:
            return {}
        return snap["windows"] if isinstance(snap["windows"], dict) else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


# ---------- the note ----------

def clock(epoch: int | None) -> str:
    return time.strftime("%a %H:%M", time.localtime(epoch)) if epoch else "unknown"


def build_note(title: str, hit: dict | None, task: str, recent: list[str], extra: list[str] | None = None) -> str:
    """A short note for a fresh run: what was being done and the last few steps. No old conversation."""
    why = (f"{hit['name'].replace('_', '-')} usage was {hit['util']:.0%}, resets {clock(hit['resets'])}"
           if hit else "usage limit hit")
    lines = [f"# Resume note · {title}", f"Stopped by the usage limit ({why}). A fresh run continues from here;",
             "check `log.md` and the files named below before redoing anything.", "", "## What it was doing", task.strip()]
    if recent:
        lines += ["", "## Last steps (oldest first)"] + [f"- {r}" for r in recent]
    for block in extra or []:
        lines += ["", block.strip()]
    text = "\n".join(lines) + "\n"
    return text if len(text) <= NOTE_MAX else text[:NOTE_MAX].rsplit("\n", 1)[0] + "\n… cut\n"


def write_note(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def take_note(path: str, cfg: dict, now: float | None = None) -> str:
    """Read the note and delete it (it is used once); '' when missing or older than note_max_age_s."""
    now = time.time() if now is None else now
    try:
        fresh = now - os.path.getmtime(path) <= cfg["note_max_age_s"]
        with open(path, encoding="utf-8") as f:
            text = f.read()
        os.remove(path)
    except OSError:
        return ""
    return text if fresh else ""


# ---------- an interactive session's transcript ----------

def one_line(text: str, n: int = 160) -> str:
    text = re.sub(r"\s+", " ", str(text)).strip()
    return text if len(text) <= n else text[: n - 1] + "…"


def transcript_summary(transcript: str, steps: int = 8, tail_bytes: int = 1 << 20) -> tuple[str, list[str]]:
    """(the last real user prompt, the last `steps` tool calls) from the tail of a session transcript."""
    with open(transcript, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - tail_bytes))
        lines = f.read().split(b"\n")
    prompt, calls = "", []
    for raw in lines:
        if b'"type"' not in raw:
            continue
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if e.get("isSidechain") or not isinstance(e, dict):
            continue
        msg = e.get("message") or {}
        content = msg.get("content")
        if e.get("type") == "user" and not e.get("isMeta"):
            text = content if isinstance(content, str) else " ".join(
                b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")
            if text.strip() and not text.lstrip().startswith(("<system-reminder", "<command-", "<local-command")):
                prompt = text
        elif e.get("type") == "assistant":
            for b in content if isinstance(content, list) else []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                    what = inp.get("description") or inp.get("command") or inp.get("file_path") or inp.get("pattern") or ""
                    calls.append(one_line(f"{b.get('name', '?')}: {what}" if what else str(b.get("name", "?"))))
    return one_line(prompt, 1200), calls[-steps:]
