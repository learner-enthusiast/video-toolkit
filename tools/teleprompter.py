#!/usr/bin/env python3
"""Teleprompter text from a project's script.md: spoken lines only, power words in CAPS, `/` and `//` kept,
one sentence per line, a blank line between beats.

usage: vt-python tools/teleprompter.py projects/<name>
writes <project>/work/teleprompter.txt, and work/teleprompter_hi.txt when there is a Hindi script
(a `# Hindi script` section in script.md, or the `<name>-hi` twin's script.md). For a twin project it
writes only the Hindi one.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from tools import script_marks as sm  # noqa: E402
from tools.twin import common  # noqa: E402
from tools.twin.save_hindi_script import extract  # noqa: E402

_LEADING_MARKS = re.compile(r"^(?:\s*(?://|/)(?=\s|$))+")


def sentences(raw: str) -> list[str]:
    """One sentence per line; a mark written after a full stop stays at the end of that line."""
    shouted = re.sub(r"\*\*([^*]+)\*\*", lambda m: m[1].upper(), raw)
    lines: list[str] = []
    for piece in re.split(r"(?<=[.?!…])(?=\s)|(?<=[.?!…][\"”’'])(?=\s)", shouted):
        marks = _LEADING_MARKS.match(piece)
        if marks and lines:
            lines[-1] = f"{lines[-1]} {marks[0].strip()}"
            piece = piece[marks.end():]
        if piece.strip():
            lines.append(re.sub(r"\s+", " ", piece).strip())
    return lines


def render(script: str) -> tuple[str, list[str]]:
    """(teleprompter text, warnings)."""
    parsed = sm.parse(script)
    spoken = [b for b in parsed.beats if b["words"]]
    if not spoken:
        raise ValueError("no spoken beat lines in this script ([B01 | HEAD] ...)")
    words = sum(len(b["words"]) for b in spoken)
    pauses = len(parsed.pauses)
    seconds = round(words / sm.WPM * 60 + pauses * sm.BEAT_PAUSE_S)
    header = (f"{words} words · about {seconds // 60}:{seconds % 60:02d} at {sm.WPM} wpm "
              f"(includes {pauses} // beat{'' if pauses == 1 else 's'} at {sm.BEAT_PAUSE_S} s)")
    blocks = ["\n".join(sentences(b["raw"])) for b in spoken]
    return header + "\n\n" + "\n\n".join(blocks) + "\n", parsed.warnings


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def scripts(project: str) -> list[tuple[str, str]]:
    """[(output file name, script text)]."""
    own = os.path.join(project, "script.md")
    if not os.path.isfile(own):
        raise SystemExit(f"no {own}")
    text = _read(own)
    if common.read_state(project).get("twin_of"):
        return [("teleprompter_hi.txt", text)]
    out = [("teleprompter.txt", text)]
    twin = os.path.join(common.twin_path(project), "script.md")
    inline = extract(text)
    if os.path.isfile(twin):
        out.append(("teleprompter_hi.txt", _read(twin)))
    elif inline and sm.parse(inline).beats:
        out.append(("teleprompter_hi.txt", inline))
    return out


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        sys.exit(__doc__)
    project = os.path.normpath(args[0])
    for name, script in scripts(project):
        try:
            content, warnings = render(script)
        except ValueError as exc:
            print(f"{name}: {exc}", file=sys.stderr)
            return 1
        path = os.path.join(project, "work", name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"{path}: {content.splitlines()[0]}")
        for warning in warnings:
            print(f"WARN {warning}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
