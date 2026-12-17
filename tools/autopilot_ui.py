"""Autopilot's terminal output: colours, durations, the ticking countdown and the comment line. No run logic.

Colours only on a terminal (NO_COLOR turns them off, FORCE_COLOR=1 keeps them in driver.out); log.txt is plain.
"""
from __future__ import annotations

import codecs
import os
import select
import shutil
import sys
import threading
import time

try:
    import termios
    import tty
except ImportError:   # not a POSIX terminal: replies are read a line at a time
    termios = tty = None

STYLES = {
    "stage": "1;36",     # bold cyan: stage banners
    "run": "36",         # cyan: a new Claude run
    "action": "37",      # plain: tool calls
    "quiet": "2",        # dim: heartbeat, token counts
    "batch": "35",       # magenta: batches
    "job": "34",         # blue: batch jobs
    "ok": "1;32",        # green: done, approved
    "fail": "1;31",      # red: failures
    "retry": "1;33",     # yellow: retries, repairs, waivers, pauses
    "ask": "1;95",       # bright magenta: needs your comment
    "reply": "1;92",     # bright green: your comment as received
}
TICKS = (60, 30, 10)     # seconds left at which a plain (not live) wait also prints a line


def use_color(stream=None) -> bool:
    stream = stream or sys.stdout
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return bool(getattr(stream, "isatty", lambda: False)())


def paint(text: str, style: str | None) -> str:
    return f"\033[{STYLES[style]}m{text}\033[0m" if style and use_color() else text


def dur(seconds: float) -> str:
    """`9s`, `4m 12s`, `1h 03m`."""
    s = int(round(seconds))
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}m {s % 60:02d}s"
    return f"{s // 3600}h {s % 3600 // 60:02d}m"


def clock(seconds: float) -> str:
    """A countdown: `02:59`, `1:02:03`; rounded up, so it reads 00:00 only when the time is over."""
    s = max(0, int(-(-seconds // 1)))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


def urgency(left: float, total: float) -> str:
    """Green while there is plenty of time, yellow under half, red in the last fifth."""
    part = left / total if total > 0 else 0
    return "ok" if part > 0.5 else "retry" if part > 0.2 else "fail"


def countdown(left: float, total: float, width: int = 20) -> str:
    full = max(0, min(width, int(-(-width * left // total)))) if total > 0 else 0
    return paint(f"⏳ {clock(left)} {'█' * full}{'░' * (width - full)}", urgency(left, total))


class Console:
    """Prints lines without breaking the live status line (countdown) under them."""

    def __init__(self):
        self.lock = threading.RLock()
        self.animate = False    # the driver turns this on when stdout is a terminal
        self.status_text = ""

    def line(self, text: str, style: str | None = None) -> None:
        with self.lock:
            clear = "\r\033[K" if self.status_text else ""
            print(clear + "\n".join(paint(part, style) for part in text.split("\n")), flush=True)
            if self.status_text:
                print(self.status_text, end="", flush=True)

    def status(self, text: str) -> None:
        """Redraw the one live line at the bottom."""
        with self.lock:
            self.status_text = text
            print("\r\033[K" + text, end="", flush=True)

    def clear(self) -> None:
        with self.lock:
            if self.status_text:
                print("\r\033[K", end="", flush=True)
                self.status_text = ""


class Editor:
    """The comment being typed: Enter sends it, a pasted or `\\`-continued newline stays inside it."""
    START, END = "\033[200~", "\033[201~"   # bracketed paste

    def __init__(self):
        self.text = ""
        self.pasting = False
        self.pending = ""   # an escape sequence split across reads

    def feed(self, data: str) -> str | None:
        """Add typed characters. Returns the comment once Enter is pressed (possibly ''), else None."""
        data, self.pending = self.pending + data, ""
        i = 0
        while i < len(data):
            c = data[i]
            if c == "\033":
                rest = data[i:]
                if rest.startswith((self.START, self.END)):
                    self.pasting = rest.startswith(self.START)
                    i += len(self.START)
                    continue
                if self.START.startswith(rest) or self.END.startswith(rest):
                    self.pending = rest
                    return None
                j = i + 1
                if data[j:j + 1] in ("[", "O"):   # arrows and other keys: skip the whole sequence
                    j += 1
                    while j < len(data) and not ("@" <= data[j] <= "~"):
                        j += 1
                i = j + 1
                continue
            i += 1
            if c in "\r\n":
                if self.pasting or i < len(data):
                    self.text += "\n"
                elif self.text.endswith("\\"):
                    self.text = self.text[:-1] + "\n"
                else:
                    return self.text.strip()
            elif c in "\x7f\b":
                self.text = self.text[:-1]
            elif c == "\x15":        # Ctrl-U
                self.text = ""
            elif c == "\x17":        # Ctrl-W
                cut = self.text.rstrip()
                self.text = cut[:cut.rfind(" ") + 1]
            elif c >= " " or c == "\t":
                self.text += c
        return None


def status_line(left: float | None, total: float, typed: str, columns: int, held: str = "⏸ timer stopped") -> str:
    """Countdown (or, with `left` None, `held`) plus the end of what is typed, within the terminal."""
    bar = 20 if columns >= 70 else 8
    room = max(8, columns - bar - 14)
    if typed:
        shown = typed.replace("\n", "⏎ ").replace("\t", " ")
        shown = shown if len(shown) <= room else "…" + shown[-(room - 1):]
    else:
        hint = "type or paste your comment, then Enter" if left is None else "1 = OK · 2 = comment, then Enter"
        shown = paint(hint[:room], "quiet")
    head = paint(held, "ask") if left is None else countdown(left, total, bar)
    return f"{head}  {paint('›', 'ask')} {shown}"


def choice(text: str) -> tuple[str | None, bool]:
    """The two numbered options. Returns (reply, hold): `1` is `ok`; `2` alone stops the timer until the comment
    comes; `2` with more lines is that comment. Anything else is the reply as it stands."""
    first, _, rest = text.strip().partition("\n")
    if first.strip() == "1" and not rest:
        return "ok", False
    if first.strip() == "2":
        return (rest.strip(), False) if rest.strip() else (None, True)
    return text, False


class ReplyFile:
    def __init__(self, path: str):
        self.path = path

    def take(self) -> str | None:
        if not os.path.isfile(self.path):
            return None
        with open(self.path, encoding="utf-8") as f:
            text = f.read().strip()
        os.replace(self.path, self.path.replace(".txt", f"-{int(time.time())}.done"))
        return text or None


def read_pasted(fd: int) -> str:
    """One typed line, or every line of a paste (they arrive together); '' when the terminal is gone."""
    data = chunk = os.read(fd, 65536)
    while chunk and select.select([fd], [], [], 0.1)[0]:
        chunk = os.read(fd, 65536)
        data += chunk
    return data.decode("utf-8", errors="replace")


def ask(timeout: float | None, path: str, console: Console, on_deadline=lambda end: None,
        remind: tuple[float, object] | None = None) -> tuple[str | None, str]:
    """Wait for a reply typed here or written to `path`. Returns (text, source): source is 'typed', 'file',
    'unsent' (time ran out on a half-typed comment, which counts) or 'none' (silence; text is None).
    Every key restarts the countdown, so typing is never cut off. Choosing `2` stops the timer for good: it then
    waits for the comment however long that takes, and `on_deadline(None)` says so.
    `timeout` None: there is no timer at all. `remind` (seconds, fn) calls fn every so often while waiting; it never
    ends the wait or sends what is half typed."""
    reply_file = ReplyFile(path)
    tty_in = bool(sys.stdin) and sys.stdin.isatty()
    live = console.animate and tty_in and termios is not None
    end: float | None = None if timeout is None else time.time() + timeout     # None: the timer is stopped
    held = "⏸ timer stopped" if timeout is not None else "⏸ waiting for you"
    on_deadline(end)
    due = time.time() + remind[0] if remind else None

    def nudge() -> None:
        nonlocal due
        if due is not None and time.time() >= due:
            due = time.time() + remind[0]
            remind[1]()

    def take(text: str) -> str | None:
        """The reply, or None when it only chose `2` (the timer is now stopped)."""
        nonlocal end
        reply, hold = choice(text)
        if not hold:
            return reply
        if end is not None:
            end = None
            on_deadline(None)
            console.line("   ⏸ timer stopped, nothing is approved. Type or paste your comment, then Enter "
                         f"(or write it to {os.path.basename(path)}).", "ask")
        return None

    if not live:
        ticks = [t for t in TICKS if timeout is not None and t < timeout]
        next_minute = (timeout or 0) - 60
        while end is None or time.time() < end:
            nudge()
            text = reply_file.take()
            if text:
                reply = take(text)
                if reply:
                    return reply, "file"
            if tty_in:
                ready, _, _ = select.select([sys.stdin], [], [], 1)
                if ready:
                    line = read_pasted(sys.stdin.fileno())
                    if not line:
                        tty_in = False   # the terminal is gone: only the reply file is left
                    elif line.strip():
                        reply = take(line.strip())
                        if reply:
                            return reply, "typed"
            else:
                time.sleep(1)
            if end is None:
                continue
            left = end - time.time()
            if (ticks and left <= ticks[0]) or (next_minute > TICKS[0] and left <= next_minute):
                console.line(f"   ⏳ {clock(left)} left to comment", urgency(left, timeout))
                ticks = [t for t in ticks if t < left - 1]
                next_minute -= 60
        return None, "none"

    fd = sys.stdin.fileno()
    before = termios.tcgetattr(fd)
    editor, decoder = Editor(), codecs.getincrementaldecoder("utf-8")(errors="replace")
    typing = True
    try:
        termios.tcflush(fd, termios.TCIFLUSH)   # keys pressed before the question must not answer it
        tty.setcbreak(fd)
        print("\033[?2004h", end="", flush=True)
        while True:
            while end is None or time.time() < end:
                nudge()
                left = None if end is None else end - time.time()
                console.status(status_line(left, timeout, editor.text, shutil.get_terminal_size().columns, held))
                text = reply_file.take()
                if text:
                    reply = take(text)
                    if reply:
                        return reply, "file"
                if not typing:
                    time.sleep(0.25)
                    continue
                ready, _, _ = select.select([fd], [], [], 0.25)
                if not ready:
                    continue
                data = os.read(fd, 4096)
                if not data:
                    if end is not None:
                        break
                    typing = False   # the terminal is gone while held: only the reply file is left
                    continue
                sent = editor.feed(decoder.decode(data))
                if sent is not None:
                    editor = Editor()
                    if sent:
                        reply = take(sent)
                        if reply:
                            return reply, "typed"
                    if not sent or end is None:
                        continue
                if end is not None:
                    end = time.time() + timeout
                    on_deadline(end)
            text = editor.text.strip()
            if not text:
                return None, "none"
            reply = take(text)
            if reply:
                return reply, "unsent"
            editor = Editor()   # a `2` typed without Enter: the timer stops all the same
    finally:
        console.clear()
        print("\033[?2004l", end="", flush=True)
        termios.tcsetattr(fd, termios.TCSADRAIN, before)


def sleep(seconds: float, label: str, console: Console) -> None:
    """A long pause with its own countdown on a terminal."""
    end = time.time() + seconds   # wall clock in short steps: a laptop that sleeps through the wait wakes on time
    if not console.animate:
        while (left := end - time.time()) > 0:
            before = time.time()
            time.sleep(min(30, left))
            if time.time() - before < 0.001:   # a stubbed sleep (tests): the clock did not move
                return
        return
    while (left := end - time.time()) > 0:
        console.status(f"{paint('⏸ ' + label, 'retry')} {paint(clock(left), 'retry')}")
        time.sleep(min(1, left))
    console.clear()
