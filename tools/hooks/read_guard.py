#!/usr/bin/env python3
"""PreToolUse hook for the Read tool: refuse files that must never be loaded whole.
Also, for Edit/Write/NotebookEdit: refuse writes under projects/**/raw/ (originals are read-only), and under a
project's work/remotion/src/ while its storyboard awaits approval (pipeline/autopilot.md → Gates).

A permissions `deny` Read rule can't do this: Claude Code also applies it to Bash
commands that name the file (tested on 2.1.332: it blocked the prescribed
`grep ... icons/icons.md`, `cp` out of raw/ and `ls raw/`). This hook only sees the
Read tool, so shell lookups and media tools keep working. Fails open.
"""
import fnmatch
import json
import os
import re
import sys

# A ranged Read this small is allowed on the lookup tables (Edit needs a prior Read).
RANGED_OK = ("icons/icons.md", "components/index-full.md", "music/index.md")
MAX_RANGE = 40
# Tables that may be read whole while they are still this small.
SMALL_OK = ("music/index.md",)

# Matched against the path relative to the toolkit root; `*` also crosses `/`.
BLOCKED = (
    ("icons/icons.md", "use bash: grep -i '<brand>' icons/icons.md"),
    ("components/index-full.md", "use bash: grep -i '^| \\[<Name>\\]' components/index-full.md"),
    ("music/index.md", "use bash: grep -i '<id or mood>' music/index.md"),
    ("music/tracks/*", "binary audio: tools/music/ measures it; music/index.md has the numbers"),
    ("projects/*/raw/*", "originals are never read; probe with ffprobe, work on copies in work/"),
    ("node_modules/*", "use bash grep for the one symbol you need"),
    ("*/node_modules/*", "use bash grep for the one symbol you need"),
    ("*.mp4", "binary media: use ffprobe or video-inspect"),
    ("*.mov", "binary media: use ffprobe or video-inspect"),
    ("*.wav", "binary media: use ffprobe or the cleaning report"),
)


def _lines(path: str) -> int:
    with open(path, "rb") as f:
        return sum(1 for _ in f)


def blocked_reason(file_path: str, root: str, limit=None) -> str | None:
    root = os.path.realpath(root)
    # Check the path as given and with symlinks resolved.
    for path in (os.path.abspath(os.path.join(root, file_path)),
                 os.path.realpath(os.path.join(root, file_path))):
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        for pattern, why in BLOCKED:
            if fnmatch.fnmatchcase(rel.lower() if pattern.startswith("*.") else rel, pattern):
                if rel in RANGED_OK and isinstance(limit, int) and 0 < limit <= MAX_RANGE:
                    continue
                if rel in SMALL_OK and _lines(path) <= MAX_RANGE:
                    continue
                return why
    return None


# Made images (stills, sheets, strips, captures, covers) stay out of the main session: each costs ~1.5k tokens
# and is re-sent on every later turn (uber-surge-pricing: 57 of them in the stage sessions). Subagents
# (vision-qa, creative-director) may Read them; a user's own reference in assets/ may be read anywhere.
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
IMAGE_DIRS = ("projects/*/work/*", "projects/*/*/work/*", "projects/*/out/*", "projects/*/*/out/*")
IMAGE_WHY = ("made images go to the vision-qa subagent (Agent, subagent_type vision-qa): give it the paths and "
             "what to check, and act on its text report; read json/boxes/fill_check numbers yourself")


def image_in_main(file_path: str, root: str) -> bool:
    if not file_path.lower().endswith(IMAGE_EXT):
        return False
    root = os.path.realpath(root)
    for path in (os.path.abspath(os.path.join(root, file_path)), os.path.realpath(os.path.join(root, file_path))):
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        if any(fnmatch.fnmatchcase(rel, pat) for pat in IMAGE_DIRS):
            return True
    return False


WRITE_TOOLS = ("Edit", "Write", "NotebookEdit", "MultiEdit")


def raw_write(file_path: str, root: str) -> bool:
    root = os.path.realpath(root)
    for path in (os.path.abspath(os.path.join(root, file_path)),
                 os.path.realpath(os.path.join(root, file_path))):
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        if fnmatch.fnmatchcase(rel, "projects/*/raw/*"):
            return True
    return False


SCENES = re.compile(r"^(projects/.+?)/work/remotion/src/(.*)$")
STORYBOARD_WHY = "storyboard not approved: yield GATE storyboard work/storyboard.md"


def storyboard_pending(file_path: str, root: str) -> bool:
    """A scene write before the approval. Only a storyboard with a `## Review` section asks for one, so older
    projects and re-edits are never locked out; a Hindi twin has no gate."""
    root = os.path.realpath(root)
    # The path as given comes first: a twin's src/ is a symlink into the English project.
    for path in (os.path.abspath(os.path.join(root, file_path)),
                 os.path.realpath(os.path.join(root, file_path))):
        m = SCENES.match(os.path.relpath(path, root).replace(os.sep, "/"))
        if not m:
            continue
        project = os.path.join(root, m.group(1))
        if project.endswith("-hi") or m.group(2).startswith("shared/"):
            return False
        board = os.path.join(project, "work", "storyboard.md")
        if not os.path.isfile(board):
            return False
        with open(board, encoding="utf-8") as f:
            if not re.search(r"^## Review\b", f.read(), re.M):
                return False
        toolkit = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        if toolkit not in sys.path:
            sys.path.insert(0, toolkit)
        from tools.project_state import authoritative_approvals
        return not authoritative_approvals(project)["approvals"]["storyboard"]["approved"]
    return False


def main() -> int:
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") in WRITE_TOOLS:
            root = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
            args = data.get("tool_input") or {}
            path = args.get("file_path") or args.get("notebook_path") or ""
            if path and raw_write(path, root):
                sys.stderr.write("Blocked by tools/hooks/read_guard.py: raw/ is read-only; work on copies in work/\n")
                return 2
            if path and storyboard_pending(path, root):
                sys.stderr.write(f"Blocked by tools/hooks/read_guard.py: {STORYBOARD_WHY}\n")
                return 2
            return 0
        if data.get("tool_name") != "Read":
            return 0
        root = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
        args = data.get("tool_input") or {}
        path = args.get("file_path") or ""
        why = blocked_reason(path, root, args.get("limit")) if path else None
        if not why and path and not data.get("agent_id") and image_in_main(path, root):
            why = IMAGE_WHY
    except Exception:
        return 0
    if why:
        sys.stderr.write(f"Blocked by tools/hooks/read_guard.py: don't Read this file; {why}\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
