#!/usr/bin/env python3
"""The swipe-file ledger and fetcher for /motion-refs (motion-refs/README.md).

usage: vt-python tools/motion_refs/refs.py [--root DIR] <command>
  sync                       read inbox.md into refs.json (new lines get ticked)
  status                     sync, then print the counts and what is waiting
  add <url> [ranges] [note]  append a line to inbox.md and sync
  next                       the ids to process, in order
  fetch <id>                 download only that shot, extract frames and strips, delete the video
  card <id> --world W --grammar-row R --summary S    record a written card
  index                      regenerate index.md (carded -> done)
  retry <id> | redo <id>     retry a failed shot | rewrite a card

refs.json is the source of truth and is saved after every step. Frames are for study only: never commit them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TOOLKIT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MAX_ATTEMPTS = 3
MAX_SHOT_S = 179.0      # 2:59: a whole reel is one entry
WHOLE_VIDEO_S = 179.0   # no range: a video up to 2:59 is studied whole
AUTO_SHOTS = 3
AUTO_LEN_S = 6.0
KEY_FRAMES = 8
MAX_KEY_FRAMES = 24     # long reel: about one key frame per 7 s
STRIP_COLS, STRIP_ROWS, STRIP_EVERY = 6, 4, 3
MAX_STRIPS = 8          # a long reel's tiles get further apart so the director reads at most 8 strip images
CARD_HEADINGS = ("## What moves", "## Camera", "## Transition in and out", "## Timing (frames at 30 fps)",
                 "## Rebuild in our toolkit", "## Do not copy")
URL = re.compile(r"https?://[^\s|<>]+")
TIME = r"(?:\d+:)?(?:\d+:)?\d+(?:\.\d+)?"
RANGE = re.compile(rf"^({TIME})\s*[-–—]\s*({TIME})$")
TRACKING = re.compile(r"^(utm_.*|si|igsh|igshid|feature|fbclid|ref|ref_src|s|pp)$")
GONE = re.compile(r"private video|video unavailable|has been removed|no longer available|account is private|"
                  r"HTTP Error 404|does not exist", re.I)


class FetchError(Exception):
    pass


# ---------- parsing ----------

def seconds(text: str) -> float:
    total = 0.0
    for part in text.split(":"):
        total = total * 60 + float(part)
    return total


def clock(s: float) -> str:
    s = round(s, 2)
    whole = int(s)
    frac = f"{s - whole:.2f}"[1:].rstrip("0").rstrip(".")
    return f"{whole // 60:02d}:{whole % 60:02d}{frac}"


def parse_range(text: str) -> str:
    m = RANGE.match(text.strip())
    if not m:
        raise ValueError(f"bad range {text!r}: use 01:12-01:20")
    a, b = seconds(m[1]), seconds(m[2])
    if b <= a:
        raise ValueError(f"range {text!r} ends before it starts")
    if b - a > MAX_SHOT_S:
        raise ValueError(f"range {text!r} is over {MAX_SHOT_S:.0f} s: one entry is one shot")
    return f"{clock(a)}-{clock(b)}"


def normalise_url(url: str) -> str:
    url = url.rstrip(".,;)")
    p = urlsplit(url)
    host = p.netloc.lower().removeprefix("www.").removeprefix("m.")
    query = [(k, v) for k, v in parse_qsl(p.query) if not TRACKING.match(k)]
    path = p.path.rstrip("/")
    video = None
    if host == "youtu.be":
        video = path.lstrip("/")
    elif host == "youtube.com":
        if path == "/watch":
            video = dict(query).get("v")
        elif path.startswith("/shorts/"):
            video = path.split("/")[2]
    if video:
        return f"https://youtu.be/{video}"
    query = [(k, v) for k, v in query if k != "t"]
    return urlunsplit(("https", host, path, urlencode(query), ""))


def source_of(url: str) -> str:
    host = urlsplit(url).netloc
    for name, hosts in (("youtube", ("youtu.be", "youtube.com")), ("instagram", ("instagram.com",)),
                        ("x", ("x.com", "twitter.com"))):
        if any(host == h or host.endswith("." + h) for h in hosts):
            return name
    return "other"


def shot_id(url: str, rng: str) -> str:
    return hashlib.sha1(f"{url}|{rng}".encode()).hexdigest()[:8]


def parse_line(line: str):
    """(url, [ranges] or [''], note), or None for a line that isn't a shot. Raises ValueError on a bad range."""
    text = line.split("←")[0].strip()
    text = re.sub(r"^[-*+]\s+", "", text)
    m = URL.match(text)
    if not m:
        return None
    url = normalise_url(m[0])
    rest = text[m.end():].strip()
    if rest.startswith("|"):
        parts = [p.strip() for p in rest[1:].split("|")]
        first, tail = parts[0], parts[1:]
    else:
        # pasted without pipes: leading range tokens, then the note
        found = re.match(rf"^((?:{TIME}\s*[-–—]\s*{TIME}\s*,?\s*)+)(.*)$", rest)
        first, tail = (found[1].strip(" ,"), [found[2].strip()]) if found else ("", [rest])
    pieces = [p for p in (x.strip() for x in first.split(",")) if p]
    if pieces and all(re.match(r"^[\d:.\s–—-]+$", p) for p in pieces):
        ranges = [parse_range(p) for p in pieces]
        note = " | ".join(t for t in tail if t)
    else:
        ranges = [""]
        note = " | ".join(t for t in [first, *tail] if t)
    return url, ranges, note


# ---------- ledger ----------

class Ledger:
    def __init__(self, root: str):
        self.root = root
        self.inbox = os.path.join(root, "inbox.md")
        self.path = os.path.join(root, "refs.json")
        try:
            with open(self.path, encoding="utf-8") as f:
                self.shots = json.load(f)["shots"]
        except FileNotFoundError:
            self.shots = []

    def save(self) -> None:
        os.makedirs(self.root, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=self.root, delete=False, encoding="utf-8", suffix=".tmp") as f:
            json.dump({"shots": self.shots}, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(f.name, self.path)

    def find(self, sid: str):
        return next((s for s in self.shots if s["id"] == sid), None)

    def need(self, sid: str):
        shot = self.find(sid)
        if not shot:
            raise SystemExit(f"no shot {sid!r} in refs.json")
        return shot

    def add(self, url: str, rng: str, note: str, auto: bool = False):
        """(entry, True if new)"""
        sid = shot_id(url, rng)
        old = self.find(sid)
        if old:
            return old, False
        shot = {"id": sid, "url": url, "range": rng, "note": note, "source": source_of(url), "title": "",
                "channel": "", "added": datetime.now(timezone.utc).date().isoformat(), "status": "pending",
                "attempts": 0, "error": "", "world": "", "grammar_row": "", "summary": "", "card": "",
                "processed": ""}
        if auto:
            shot["auto"] = True
        self.shots.append(shot)
        return shot, True

    def sync(self) -> list[str]:
        """Read new inbox lines. Ticks them in place; never deletes or reorders a line."""
        if not os.path.exists(self.inbox):
            return []
        with open(self.inbox, encoding="utf-8") as f:
            lines = f.read().split("\n")
        report, hidden, changed = [], False, False
        for i, line in enumerate(lines):
            if line.lstrip().startswith(("```", "~~~")):
                hidden = not hidden
                continue
            if "<!--" in line:
                hidden = "-->" not in line
                continue
            if hidden:
                hidden = "-->" not in line
                continue
            if "✓" in line:
                continue
            try:
                parsed = parse_line(line)
            except ValueError as e:
                report.append(f"inbox line {i + 1} NOT synced: {e}")
                continue
            if not parsed:
                continue
            url, ranges, note = parsed
            ids = []
            for rng in ranges:
                shot, new = self.add(url, rng, note)
                ids.append(shot["id"])
                report.append(f"{'added' if new else 'duplicate, skipped'} {shot['id']} {url} {rng}".rstrip())
            lines[i] = f"{line.rstrip()}  ✓ {', '.join(ids)}"
            changed = True
        # the ledger first: if the tick is lost, the next sync finds the same ids and just ticks again
        if changed:
            self.save()
            with open(self.inbox, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
        return report

    def queue(self) -> list[dict]:
        return [s for s in self.shots if s["status"] in ("pending", "fetched", "carded")
                or (s["status"] == "failed" and s["attempts"] < MAX_ATTEMPTS)]

    def counts(self) -> str:
        n = {k: sum(s["status"] == k for s in self.shots) for k in ("done", "pending", "failed", "fetched", "carded", "skipped")}
        line = f"done {n['done']} · pending {n['pending']} · failed {n['failed']}"
        extra = [f"{k} {n[k]}" for k in ("fetched", "carded", "skipped") if n[k]]
        return line + (f"   (also: {', '.join(extra)})" if extra else "")


def describe(s: dict) -> str:
    bits = [s["id"], s["status"], s["url"], s["range"] or "(no range)"]
    if s.get("note"):
        bits.append(f"· {s['note']}")
    if s.get("error"):
        bits.append(f"· {s['error']}")
    return "  ".join(bits)


# ---------- fetching ----------

def run(cmd: list[str], timeout: int = 900) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as e:
        raise FetchError(f"{os.path.basename(cmd[0])} timed out after {timeout} s") from e
    except FileNotFoundError as e:
        raise FetchError(f"{cmd[0]} is not installed (global CLI: see /setup)") from e


def last_error(proc: subprocess.CompletedProcess) -> str:
    lines = [x for x in proc.stderr.splitlines() if x.startswith("ERROR")] or proc.stderr.splitlines()
    return (lines[-1] if lines else f"exit {proc.returncode}")[:300]


def ytdlp(url: str, args: list[str]) -> subprocess.CompletedProcess:
    """yt-dlp, retried with my Chrome cookies for sites that want a login."""
    base = ["yt-dlp", "--no-playlist", "--no-warnings"]
    proc = run([*base, *args, url])
    if proc.returncode and source_of(url) in ("instagram", "x") and not GONE.search(proc.stderr):
        retry = run([*base, "--cookies-from-browser", "chrome", *args, url])
        if retry.returncode:
            raise FetchError(f"needs a login and Chrome cookies didn't work: {last_error(retry)}")
        return retry
    if proc.returncode:
        raise FetchError(last_error(proc))
    return proc


def probe_remote(url: str) -> dict:
    info = json.loads(ytdlp(url, ["-J", "--skip-download"]).stdout)
    return {"title": info.get("title") or "", "channel": info.get("channel") or info.get("uploader") or "",
            "duration": info.get("duration")}


def download(url: str, rng: str, out_dir: str, max_height: int = 1080) -> str:
    args = ["-f", f"bv*[height<={max_height}]+ba/b[height<={max_height}]/bv*/b", "-o", os.path.join(out_dir, "clip.%(ext)s")]
    if rng:
        a, b = (seconds(x) for x in rng.split("-"))
        args += ["--download-sections", f"*{a}-{b}", "--force-keyframes-at-cuts"]
    ytdlp(url, args)
    files = [f for f in os.listdir(out_dir) if f.startswith("clip.") and not f.endswith(".part")]
    if not files:
        raise FetchError("yt-dlp finished but wrote no video")
    return os.path.join(out_dir, files[0])


def video_seconds(path: str) -> float:
    proc = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    if proc.returncode:
        raise FetchError("ffprobe could not read the download")
    return float(proc.stdout.strip())


def ffmpeg(args: list[str]) -> None:
    proc = run(["ffmpeg", "-nostdin", "-v", "error", "-y", *args])
    if proc.returncode:
        raise FetchError(f"ffmpeg: {last_error(proc)}")


def extract(video: str, out_dir: str) -> dict:
    """~8 key frames and the motion strips (one frame every 3 frames at 30 fps, tiled)."""
    length = video_seconds(video)
    keys = min(MAX_KEY_FRAMES, max(KEY_FRAMES, round(length / 7)))
    per_strip = STRIP_COLS * STRIP_ROWS
    every = max(STRIP_EVERY, math.ceil(length * 30 / (MAX_STRIPS * per_strip)))
    for i in range(keys):
        at = length * (i + 0.5) / keys
        ffmpeg(["-ss", f"{at:.3f}", "-i", video, "-frames:v", "1", "-vf", "scale='min(720,iw)':-2", "-q:v", "3",
                os.path.join(out_dir, f"key_{i + 1:02d}.jpg")])
    label = "f%{eif\\:n\\:d}"
    vf = (f"fps=30,drawtext=text='{label}':x=8:y=h-th-10:fontsize=h/22:fontcolor=white:box=1:boxcolor=black@0.65,"
          f"select='not(mod(n\\,{every}))',scale=270:-2,tile={STRIP_COLS}x{STRIP_ROWS}:padding=6:color=0x777777")
    ffmpeg(["-i", video, "-vf", vf, "-fps_mode", "passthrough", "-q:v", "4", os.path.join(out_dir, "strip_%02d.jpg")])
    frames = math.floor(length * 30)
    return {"seconds": round(length, 2), "frames_30fps": frames, "strip_every": every}


def scene_times(video: str, threshold: float = 0.12) -> list[tuple[float, float]]:
    """(time, scene score) of every frame that changes a lot."""
    proc = run(["ffmpeg", "-nostdin", "-i", video, "-vf", f"select='gt(scene\\,{threshold})',metadata=print", "-an", "-f", "null", "-"])
    if proc.returncode:
        raise FetchError("ffmpeg scene detection failed")
    out, when = [], None
    for line in proc.stderr.splitlines():
        if "pts_time:" in line:
            when = float(line.split("pts_time:")[1].split()[0])
        elif "lavfi.scene_score=" in line and when is not None:
            out.append((when, float(line.rsplit("=", 1)[1])))
    return out


def pick_moments(changes: list[tuple[float, float]], length: float, count: int = AUTO_SHOTS, span: float = AUTO_LEN_S) -> list[str]:
    """The `count` busiest non-overlapping windows of `span` seconds, in video order."""
    windows = []
    for t, _ in changes:
        start = max(0.0, min(t - span / 3, length - span))
        busy = sum(score for u, score in changes if start <= u < start + span)
        windows.append((busy, round(start, 1)))
    picked: list[float] = []
    for _, start in sorted(windows, key=lambda w: (-w[0], w[1])):
        if all(abs(start - p) >= span for p in picked):
            picked.append(start)
        if len(picked) == count:
            break
    return [f"{clock(s)}-{clock(min(length, s + span))}" for s in sorted(picked)]


def frames_dir(ledger: Ledger, sid: str) -> str:
    return os.path.join(ledger.root, "frames", sid)


def has_frames(ledger: Ledger, sid: str) -> bool:
    d = frames_dir(ledger, sid)
    return os.path.isdir(d) and any(f.startswith("strip_") for f in os.listdir(d))


def fetch(ledger: Ledger, sid: str) -> str:
    shot = ledger.need(sid)
    if shot["status"] in ("done", "skipped"):
        raise SystemExit(f"{sid} is {shot['status']}: never downloaded again (use redo to rewrite its card)")
    if shot["status"] in ("fetched", "carded") and has_frames(ledger, sid):
        return f"{sid}: frames already there ({frames_dir(ledger, sid)})"
    out = frames_dir(ledger, sid)
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="dl-", dir=out)
    try:
        meta = probe_remote(shot["url"])
        shot["title"], shot["channel"] = meta["title"], meta["channel"]
        rng = shot["range"]
        if not rng and (meta["duration"] or 0) > WHOLE_VIDEO_S:
            # long video, no range: find the strongest motion moments and queue them as their own shots
            low = download(shot["url"], "", tmp, max_height=360)
            ranges = pick_moments(scene_times(low), video_seconds(low))
            if not ranges:
                raise FetchError("no strong motion moment found: give a range")
            ids = [ledger.add(shot["url"], r, shot["note"], auto=True)[0] for r in ranges]
            for child in ids:
                child["title"], child["channel"] = meta["title"], meta["channel"]
            shot.update(status="skipped", error=f"split into auto shots {', '.join(c['id'] for c in ids)}")
            ledger.save()
            return f"{sid}: {shot['error']}"
        clip = download(shot["url"], rng, tmp)
        info = extract(clip, out)
        if not rng and info["seconds"] > WHOLE_VIDEO_S + 1:
            raise FetchError(f"the video is {info['seconds']:.0f} s: give a range")
        shot.update(status="fetched", error="", **info)
        ledger.save()
        return f"{sid}: fetched {info['seconds']} s -> {out}"
    except FetchError as e:
        gone = bool(GONE.search(str(e)))
        shot["attempts"] += 1
        shot.update(status="skipped" if gone else "failed", error=str(e))
        ledger.save()
        return f"{sid}: {shot['status']}: {e}"
    finally:
        # only frames are kept
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.isdir(out) and not os.listdir(out):
            os.rmdir(out)


# ---------- cards and index ----------

def card(ledger: Ledger, sid: str, world: str, row: str, summary: str) -> None:
    shot = ledger.need(sid)
    rel = f"cards/{sid}.md"
    path = os.path.join(ledger.root, rel)
    if not os.path.isfile(path):
        raise SystemExit(f"no card at {path}")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    missing = [h for h in CARD_HEADINGS if h not in text]
    if missing:
        raise SystemExit(f"{rel} is missing: {', '.join(missing)}")
    shot.update(status="carded", card=rel, world=world, grammar_row=row, summary=summary, error="",
                processed=datetime.now(timezone.utc).date().isoformat())
    ledger.save()


def cell(text: str) -> str:
    return str(text).replace("|", "/").replace("\n", " ")


def index(ledger: Ledger) -> str:
    for s in ledger.shots:
        if s["status"] == "carded":
            s["status"] = "done"
    ledger.save()
    out = ["# Swipe file index", "",
           "Generated from `refs.json` by `tools/motion_refs/refs.py index`: don't edit. Grep this file for a world or a "
           "grammar row, then open only the cards that match.", "", f"**{ledger.counts()}**", "", "## Technique cards", ""]
    cards = [s for s in ledger.shots if s["status"] == "done" and s["card"]]
    out += [f"- `{s['id']}` · world: {cell(s['world'])} · row: {cell(s['grammar_row'])} · {cell(s['summary'])} → [{s['card']}]({s['card']})"
            for s in sorted(cards, key=lambda s: (s["world"], s["id"]))] or ["None yet."]
    out += ["", "## Status", "", "| id | status | source | range | title / url | note | error |", "|---|---|---|---|---|---|---|"]
    for s in ledger.shots:
        auto = " (auto)" if s.get("auto") else ""
        out.append(f"| {s['id']} | {s['status']}{auto} | {s['source']} | {s['range'] or '—'} | {cell(s['title'] or s['url'])} | {cell(s['note']) or '—'} | {cell(s['error']) or '—'} |")
    text = "\n".join(out) + "\n"
    with open(os.path.join(ledger.root, "index.md"), "w", encoding="utf-8") as f:
        f.write(text)
    return text


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="swipe-file ledger (motion-refs/)")
    ap.add_argument("--root", default=os.path.join(TOOLKIT, "motion-refs"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("sync", "status", "next", "index"):
        sub.add_parser(name)
    a = sub.add_parser("add")
    a.add_argument("url")
    a.add_argument("rest", nargs="*")
    for name in ("fetch", "retry", "redo"):
        sub.add_parser(name).add_argument("id")
    c = sub.add_parser("card")
    c.add_argument("id")
    for flag in ("--world", "--grammar-row", "--summary"):
        c.add_argument(flag, required=True)
    args = ap.parse_args(argv)
    ledger = Ledger(args.root)

    if args.cmd in ("sync", "status", "add"):
        if args.cmd == "add":
            rest = list(args.rest)
            rng = rest.pop(0) if rest and RANGE.match(rest[0].split(",")[0].strip()) else ""
            line = " | ".join(x for x in (args.url, rng, " ".join(rest)) if x)
            if not parse_line(line):
                raise SystemExit(f"not a link: {args.url!r}")
            os.makedirs(args.root, exist_ok=True)
            old = ""
            if os.path.exists(ledger.inbox):
                with open(ledger.inbox, encoding="utf-8") as f:
                    old = f.read()
            with open(ledger.inbox, "a", encoding="utf-8") as f:
                f.write(("\n" if old and not old.endswith("\n") else "") + line + "\n")
        for line in ledger.sync():
            print(line)
        if args.cmd == "status":
            print(ledger.counts())
            for s in ledger.queue():
                print("  " + describe(s))
            for s in ledger.shots:
                if s["status"] == "failed" and s["attempts"] >= MAX_ATTEMPTS:
                    print(f"  gave up after {MAX_ATTEMPTS} tries: {describe(s)}")
    elif args.cmd == "next":
        for s in ledger.queue():
            print(s["id"], s["status"], sep="\t")
    elif args.cmd == "fetch":
        print(fetch(ledger, args.id))
    elif args.cmd == "card":
        card(ledger, args.id, args.world, args.grammar_row, args.summary)
        print(f"{args.id}: carded")
    elif args.cmd == "index":
        index(ledger)
        print(ledger.counts())
    elif args.cmd == "retry":
        shot = ledger.need(args.id)
        if shot["status"] not in ("failed", "skipped"):
            raise SystemExit(f"{args.id} is {shot['status']}, not failed")
        shot.update(status="pending", attempts=0, error="")
        ledger.save()
        print(f"{args.id}: pending again")
    elif args.cmd == "redo":
        shot = ledger.need(args.id)
        if shot["status"] not in ("done", "carded", "fetched"):
            raise SystemExit(f"{args.id} is {shot['status']}: there is no card to rewrite")
        shot.update(status="fetched" if has_frames(ledger, args.id) else "pending", attempts=0, error="")
        ledger.save()
        print(f"{args.id}: {shot['status']} (rewrite its card)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
