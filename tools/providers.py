"""Claude → Codex failover: which provider runs the next autopilot step (pipeline/provider-failover.md).

Plain code, 0 tokens except the live checks (Claude: one Haiku line; Codex: account/rateLimits/read, 0 tokens,
else one gpt-6-luna line). State is account-wide, so it lives in `.hook-state/provider.json` (gitignored):
{"current": "claude"|"codex", "blocked_until": {provider: epoch|null}, "windows": {provider: {...}}, "why": {...}}

Rules:
- Start on Claude (first run ever). Stay on the current provider until it is blocked (limit or threshold).
- Blocked: live-check the other one; free → switch. Neither free → wait for the earliest reset, live-check that
  provider, run on it. A reset on the other side never triggers a switch.
"""
from __future__ import annotations

import glob
import json
import os
import select
import subprocess
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROVIDERS = ("claude", "codex")
NAMES = ("five_hour", "seven_day")
WINDOW_BY_MINUTES = {300: "five_hour", 10080: "seven_day"}
UNKNOWN_RESET_WAIT = 1800   # a limit without a reset time: look again in 30 min
CODEX_SESSIONS = os.path.expanduser("~/.codex/sessions")


def other(provider: str) -> str:
    return "codex" if provider == "claude" else "claude"


# ---------- config ----------

def routing(root: str = ROOT) -> dict:
    with open(os.path.join(root, "config", "model-routing.json"), encoding="utf-8") as f:
        return json.load(f)


def model(provider: str, tier: str, root: str = ROOT) -> tuple[str, str | None]:
    """(model id, effort) of a tier on a provider. Codex: config/model-routing.json → codex.models."""
    cfg = routing(root)
    if provider == "codex":
        block = cfg["codex"]["models"].get(tier) or cfg["codex"]["models"]["production"]
    else:
        block = cfg["models"].get(tier) or cfg["models"]["production"]
    return block["id"], block.get("default_effort")


def thresholds(cfg: dict) -> dict:
    """{'five_hour': 0.98, 'seven_day': 0.99}: config/usage_limit.json, the same for both providers."""
    return {n: cfg[n] for n in NAMES}


# ---------- usage readings ----------

def codex_windows(rl: dict | None) -> dict[str, dict]:
    """Codex `rate_limits` (session log: used_percent/resets_at/window_minutes; app-server: usedPercent/resetsAt/
    windowDurationMins) → {'five_hour': {'util': 0.01, 'resets': epoch}, 'seven_day': …}."""
    out: dict[str, dict] = {}
    if not isinstance(rl, dict):
        return out
    for key in ("primary", "secondary"):
        w = rl.get(key)
        if not isinstance(w, dict):
            continue
        pct = w.get("used_percent", w.get("usedPercent"))
        mins = w.get("window_minutes", w.get("windowDurationMins"))
        name = WINDOW_BY_MINUTES.get(mins) or ("five_hour" if key == "primary" else "seven_day")
        if isinstance(pct, (int, float)) and not isinstance(pct, bool):
            out[name] = {"util": pct / 100, "resets": w.get("resets_at", w.get("resetsAt"))}
    reached = rl.get("rate_limit_reached_type", rl.get("rateLimitReachedType"))
    if reached and out:   # the limit is hit: the fullest window counts as full
        name = max(out, key=lambda n: out[n]["util"])
        out[name] = {**out[name], "util": 1.0}
    return out


def over(windows: dict, th: dict, now: float | None = None) -> dict | None:
    """The window at or over its threshold and not reset yet; with several, the latest reset wins."""
    now = time.time() if now is None else now
    hit = []
    for name in NAMES:
        w = (windows or {}).get(name)
        if not w or w.get("util") is None or w["util"] < th[name]:
            continue
        if w.get("resets") and w["resets"] <= now:
            continue
        hit.append({"name": name, "util": w["util"], "resets": w.get("resets")})
    return max(hit, key=lambda h: h["resets"] or 0) if hit else None


def live_claude(root: str = ROOT, timeout: int = 120) -> dict | None:
    """One Haiku line; its stream's rate_limit_event has both windows (checked on 2.1.351)."""
    from tools import usage_limit as ul
    mid, _ = model("claude", "worker", root)
    try:
        r = subprocess.run(["claude", "-p", "Reply with exactly: OK", "--model", mid, "--output-format", "stream-json",
                            "--verbose"], cwd=root, capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=dict(os.environ, VT_AUTOPILOT="1", VT_LIVE_CHECK="1"))
    except (OSError, subprocess.TimeoutExpired):
        return None
    windows: dict = {}
    for line in r.stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if isinstance(ev, dict) and ev.get("type") == "rate_limit_event":
            windows.update(ul.windows_from_event(ev))
    if not windows and r.returncode != 0 and "limit" in (r.stdout + r.stderr).lower():
        return {"five_hour": {"util": 1.0, "resets": None}}
    return windows or None


def codex_app_server_limits(timeout: int = 30) -> dict | None:
    """account/rateLimits/read over the app-server's stdio JSON-RPC: 0 tokens (confirmed on 0.178.0)."""
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"clientInfo": {"name": "vt-autopilot",
                                                                                         "version": "1"}}},
            {"jsonrpc": "2.0", "method": "initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "account/rateLimits/read"}]
    try:
        proc = subprocess.Popen(["codex", "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True)
    except OSError:
        return None
    try:
        proc.stdin.write("".join(json.dumps(m) + "\n" for m in msgs))
        proc.stdin.flush()
        end = time.time() + timeout
        while time.time() < end:
            ready, _, _ = select.select([proc.stdout], [], [], max(0.1, end - time.time()))
            if not ready:
                break
            line = proc.stdout.readline()
            if not line:
                break
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if msg.get("id") == 2:
                res = msg.get("result") or {}
                return res.get("rateLimits") if not msg.get("error") else None
    finally:
        proc.kill()
        proc.wait()
    return None


def rollout_path(thread_id: str) -> str | None:
    found = glob.glob(os.path.join(CODEX_SESSIONS, "*", "*", "*", f"rollout-*-{thread_id}.jsonl"))
    return max(found, key=os.path.getmtime) if found else None


def rollout_rate_limits(path: str) -> dict | None:
    """The last `rate_limits` in a Codex session log (token_count events)."""
    last = None
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if '"rate_limits"' not in line:
                    continue
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                rl = (ev.get("payload") or {}).get("rate_limits")
                last = rl if isinstance(rl, dict) else last
    except OSError:
        return None
    return last


def live_codex(root: str = ROOT, timeout: int = 120) -> dict | None:
    rl = codex_app_server_limits()
    if rl:
        return codex_windows(rl)
    mid, _ = model("codex", "worker", root)   # fallback: one gpt-6-luna line, then its session log
    try:
        r = subprocess.run(["codex", "exec", "--json", "--profile", "autopilot", "-m", mid, "-s", "read-only",
                            "-C", root, "Reply with exactly: OK"], capture_output=True, text=True,
                           timeout=timeout, stdin=subprocess.DEVNULL, env=dict(os.environ, VT_LIVE_CHECK="1"))
    except (OSError, subprocess.TimeoutExpired):
        return None
    tid = None
    for line in r.stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if isinstance(ev, dict) and ev.get("type") == "thread.started":
            tid = ev.get("thread_id")
    path = rollout_path(tid) if tid else None
    rl = rollout_rate_limits(path) if path else None
    if rl:
        return codex_windows(rl)
    if "usage limit" in (r.stdout + r.stderr).lower():
        return {"five_hour": {"util": 1.0, "resets": None}}
    return None


LIVE = {"claude": live_claude, "codex": live_codex}


# ---------- state ----------

def state_path(root: str = ROOT) -> str:
    return os.path.join(root, ".hook-state", "provider.json")


def load_state(root: str = ROOT) -> dict:
    try:
        with open(state_path(root), encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {}
    st.setdefault("current", "claude")
    st.setdefault("blocked_until", {p: None for p in PROVIDERS})
    st.setdefault("windows", {})
    st.setdefault("why", {})
    return st


def save_state(st: dict, root: str = ROOT) -> None:
    path = state_path(root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1)
    os.replace(tmp, path)


def block(st: dict, provider: str, hit: dict | None, now: float, why: str) -> None:
    """Mark a provider blocked until its (latest) reset; unknown reset: look again in 30 min."""
    until = (hit or {}).get("resets") or (now + UNKNOWN_RESET_WAIT)
    st["blocked_until"][provider] = max(until, st["blocked_until"].get(provider) or 0)
    st["why"][provider] = why


def is_blocked(st: dict, provider: str, now: float) -> bool:
    until = st["blocked_until"].get(provider)
    return bool(until and until > now)


# ---------- the decision ----------

def choose(st: dict, th: dict, now_fn=time.time, live=None, sleep=None, say=lambda s: None,
           root: str = ROOT, allowed: tuple = PROVIDERS) -> str:
    """The provider for the next step, only ever one of `allowed` (single-provider mode: nothing else is checked). May sleep until a reset. Updates st (the caller saves it).
    live(provider) -> windows | None (None = unreadable: counts as not free); sleep(seconds, provider)."""
    live = live or (lambda p: LIVE[p](root))
    sleep = sleep or (lambda s, p: time.sleep(s))
    cur = st.get("current") or "claude"
    if not st["blocked_until"].get(cur):
        return cur   # not blocked since the last check: stay, no live check needed
    while True:
        now = now_fn()
        # the current one first: after its reset it stays if free
        for p in [p for p in (cur, other(cur)) if p in allowed]:
            if is_blocked(st, p, now):
                continue
            w = live(p)
            st["windows"][p] = w or {}
            hit = over(w or {}, th, now) if w else {"name": "unreadable", "util": None, "resets": None}
            if hit is None:
                st["blocked_until"][p] = None
                if p != cur:
                    say(f"switch {cur} → {p}: {cur} {st['why'].get(cur, 'blocked')}; {p} free")
                st["current"] = p
                return p
            block(st, p, hit if hit["name"] != "unreadable" else None, now,
                  f"{hit['name']} at {hit['util']:.0%}" if hit.get("util") is not None else "usage unreadable")
        first = min(allowed, key=lambda p: st["blocked_until"].get(p) or 0)
        until = st["blocked_until"][first] or now
        head = "both providers blocked: waiting for" if len(allowed) > 1 else "limit: waiting for"
        say(f"{head} {first} (resets {time.strftime('%a %H:%M', time.localtime(until))})")
        sleep(max(60, int(until - now) + 90), first)   # wall-clock reset times: a sleeping laptop is fine
