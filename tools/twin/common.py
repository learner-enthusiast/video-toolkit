"""Paths and facts shared by the Hindi twin tools (pipeline/hindi-twin.md)."""
from __future__ import annotations

import glob
import json
import os
import re

from tools import project_state as pst
from tools.project_log_lock import project_log_lock

SUFFIX = "-hi"                      # the twin's project folder
TAG = "-hindi"                      # its deliverables, in the English project's out/
KINDS = {"main": "_9x16.mp4", "main_srt": "_9x16.srt", "trailer": "_trailer_9x16.mp4", "trailer_srt": "_trailer_9x16.srt"}
HINDI_FILE = re.compile(rf"{TAG}(_trailer)?_9x16\.(mp4|srt)$")
COVER_LANGS = ("english", "hindi")
COVER_EXPORT = re.compile(r"^thumbnail_9x16\.(png|jpe?g)$")
HINDI_BRAND = re.compile(r"^[ \t]*(?:[-*] )?\**Hindi brand:\**[ \t]*(.*)$", re.I | re.M)


def twin_path(english: str) -> str:
    return os.path.normpath(english) + SUFFIX


def read_state(project: str) -> dict:
    state, err = pst.try_load_state(project)
    return {} if err else state


def english_of(twin: str) -> str:
    """The English project a twin points at (project-state.json `twin_of`, a sibling folder)."""
    name = read_state(twin).get("twin_of")
    if not name:
        raise SystemExit(f"{twin}: project-state.json has no twin_of (create it with tools/twin/new_twin.py)")
    parent = os.path.dirname(os.path.normpath(twin))
    if os.path.basename(os.path.normpath(twin)) in ("", ".", ".."):   # run from work/ as ".."
        parent = os.path.relpath(os.path.dirname(os.path.abspath(twin)))
    return os.path.join(parent, name)


def composition(english: str) -> dict:
    """The English composition the twin follows: project-state.json `composition` {remotion, out}, relative to
    the English project (`project_state.py set-composition`). Empty = the defaults, work/remotion and out/."""
    return read_state(english).get("composition") or {}


def english_remotion(english: str) -> str:
    return os.path.join(english, composition(english).get("remotion") or os.path.join("work", "remotion"))


def english_out(english: str) -> str:
    """Where the approved English final lives, and where the twin's files go next to it."""
    return os.path.join(english, composition(english).get("out") or "out")


def english_thumb(english: str) -> str:
    """The composition's thumb/ (next to its remotion/ folder), else work/thumb."""
    own = os.path.join(os.path.dirname(os.path.normpath(english_remotion(english))), "thumb")
    return own if os.path.isdir(own) else os.path.join(english, "work", "thumb")


def english_main(english: str) -> str | None:
    """The delivered English main video: out/<stem>_9x16.mp4 (not the trailer, never a Hindi file)."""
    found = sorted(p for p in glob.glob(os.path.join(glob.escape(english_out(english)), "*_9x16.mp4"))
                   if not p.endswith("_trailer_9x16.mp4") and not HINDI_FILE.search(p))
    return found[0] if len(found) == 1 else None


def english_stem(english: str) -> str | None:
    main = english_main(english)
    return os.path.basename(main)[: -len("_9x16.mp4")] if main else None


def hindi_out(english_project: str, kind: str) -> str:
    """Where a twin delivers `kind` (KINDS): <english>/out/<stem>-hindi..."""
    if kind not in KINDS:
        raise ValueError(f"unknown deliverable {kind!r}: use one of {', '.join(KINDS)}")
    stem = english_stem(english_project)
    if not stem:
        raise SystemExit(f"no single delivered main video in {english_out(english_project)}")
    return os.path.join(english_out(english_project), stem + TAG + KINDS[kind])


def has_trailer(english: str) -> bool:
    """The trailer is opt-in: a twin makes one only when the English video delivered one."""
    stem = english_stem(english)
    return bool(stem) and os.path.isfile(os.path.join(english_out(english), stem + KINDS["trailer"]))


def twin_kinds(english: str) -> list[str]:
    return [kind for kind in KINDS if has_trailer(english) or not kind.startswith("trailer")]


def twin_deliverables(english: str) -> list[str] | None:
    """The only files a twin ships, by name; they live in the English out/."""
    return [os.path.basename(hindi_out(english, kind)) for kind in twin_kinds(english)] if english_stem(english) else None


def project_of(work_dir: str) -> str:
    """The project a work folder (work/ or work/v2/) belongs to."""
    path = os.path.abspath(work_dir)
    while os.path.basename(path) and os.path.basename(path) != "work":
        path = os.path.dirname(path)
    return os.path.dirname(path) if os.path.basename(path) == "work" else os.path.dirname(os.path.abspath(work_dir))


def is_twin(project: str) -> bool:
    """A damaged state file stops here: a twin read as an ordinary project would deliver to the wrong out/."""
    state, err = pst.try_load_state(project)
    if err and err != "NO_STATE":
        raise SystemExit(f"{project}: project-state.json unreadable ({err})")
    return not err and bool(state.get("twin_of"))


def _manifest(twin: str) -> str:
    return os.path.join(twin, "work", "twin", "outputs.json")


def owned(twin: str) -> set[str]:
    """names this twin has written into the English out/"""
    if not os.path.isfile(_manifest(twin)):
        return set()
    with open(_manifest(twin), encoding="utf-8") as f:
        return set(json.load(f)["files"])


def record(twin: str, names) -> None:
    files = sorted(owned(twin) | set(names))
    os.makedirs(os.path.dirname(_manifest(twin)), exist_ok=True)
    with open(_manifest(twin), "w", encoding="utf-8") as f:
        json.dump({"files": files}, f, indent=1)


def claim(twin: str, kinds) -> list[str]:
    """The paths to write `kinds` to. Stops, writing nothing, if one exists and this twin didn't make it."""
    paths = [hindi_out(english_of(twin), kind) for kind in kinds]
    mine = owned(twin)
    clash = [p for p in paths if os.path.lexists(p) and os.path.basename(p) not in mine]
    if clash:
        raise SystemExit("STOP, tell me: these exist and this twin did not write them: " + ", ".join(clash))
    record(twin, [os.path.basename(p) for p in paths])
    return paths


def cover_dir(project: str, lang: str, brands_differ: bool) -> str:
    """Where the thumbnail set of `lang` lives, in the ENGLISH project. Same brand: both use out/thumbnail/."""
    if lang not in COVER_LANGS:
        raise ValueError(f"lang must be one of {COVER_LANGS}, not {lang!r}")
    base = os.path.join(project, "out", "thumbnail")
    return os.path.join(base, lang) if brands_differ else base


def cover_export(project: str, lang: str, brands_differ: bool) -> str:
    """The exported 1080x1920 cover: out/thumbnail_9x16.png, or inside the language folder."""
    folder = cover_dir(project, lang, brands_differ) if brands_differ else os.path.join(project, "out")
    return os.path.join(folder, "thumbnail_9x16.png")


def brands_differ(project: str) -> bool:
    """For a twin or an English project: does the Hindi video use another brand? Before a twin exists this is
    the `Hindi brand:` line in the English script.md."""
    if is_twin(project):
        return hindi_brand(project) != english_brand(english_of(project))
    twin = twin_path(project)
    if is_twin(twin):
        return brands_differ(twin)
    script = os.path.join(project, "script.md")
    brand = None
    if os.path.isfile(script):
        with open(script, encoding="utf-8") as f:
            brand = hindi_brand_in(f.read())
    return brand is not None and brand != english_brand(project)


def loose_covers(english: str) -> list[str]:
    """thumbnail files that sit outside english/ and hindi/"""
    out = os.path.join(english, "out")
    thumbs = os.path.join(out, "thumbnail")
    found = [os.path.join(thumbs, n) for n in sorted(os.listdir(thumbs)) if n not in COVER_LANGS] if os.path.isdir(thumbs) else []
    if os.path.isdir(out):
        found += [os.path.join(out, n) for n in sorted(os.listdir(out)) if COVER_EXPORT.match(n)]
    return found


def cover_moves(english: str) -> list[tuple[str, str]]:
    """(from, to) to put the loose English covers into out/thumbnail/english/"""
    target = cover_dir(english, "english", True)
    return [(src, os.path.join(target, os.path.basename(src))) for src in loose_covers(english)]


def check_moves(moves) -> list[str]:
    """targets that already exist, or that two sources share"""
    targets = [to for _, to in moves]
    return sorted({to for to in targets if os.path.lexists(to) or targets.count(to) > 1})


def repoint_social(english: str, moves) -> list[str]:
    """a moved cover keeps its `thumbnail` entry in <name>_social.json true; only that value is edited"""
    out = os.path.join(english, "out")
    renamed = {os.path.relpath(a, out): os.path.relpath(b, out) for a, b in moves}
    for a, b in moves:
        if os.path.isdir(b):
            for folder, _, files in os.walk(b):
                for n in files:
                    new = os.path.relpath(os.path.join(folder, n), out)
                    renamed[os.path.join(os.path.relpath(a, out), os.path.relpath(os.path.join(folder, n), b))] = new
    changed = []
    for path in glob.glob(os.path.join(glob.escape(out), "*_social.json")):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        new = text
        for old, to in renamed.items():
            new = new.replace(f'"{old}"', f'"{to}"')
        if new != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
            changed.append(path)
    return changed


def do_moves(moves) -> None:
    clash = check_moves(moves)
    if clash:
        raise SystemExit("STOP, tell me: move targets already exist: " + ", ".join(clash))
    for src, to in moves:
        os.makedirs(os.path.dirname(to), exist_ok=True)
        os.rename(src, to)


def log_moves(projects, title: str, moves, base: str) -> None:
    """append the move to each project's log.md (append only)"""
    lines = [f"### {title}"] + [f"- moved `{os.path.relpath(a, base)}` → `{os.path.relpath(b, base)}`" for a, b in moves]
    for project in projects:
        with project_log_lock(project):
            pst.append_log_line(project, "\n".join(lines))


def split_covers(twin: str) -> list[tuple[str, str]]:
    """A Hindi brand that turned up after English Deliver: move the English covers into english/."""
    if not brands_differ(twin):
        return []
    english = english_of(twin)
    moves = cover_moves(english)
    if moves:
        do_moves(moves)
        repoint_social(english, moves)
        log_moves((english, twin), "Hindi twin: English covers moved to out/thumbnail/english/ (different Hindi brand)",
                  moves, os.path.dirname(os.path.normpath(english)) or ".")
    return moves


def hindi_brand_in(text: str) -> int | None:
    """The `Hindi brand: <1|2|3|4>` line of a prompt or script.md. None if absent or still the template's <...>."""
    found = HINDI_BRAND.search(text)
    value = found.group(1).strip() if found else ""
    if not value or value.startswith("<"):
        return None
    number = re.match(r"([1234])(?![\w.|/])(?!\s*[|,/])", value)
    if not number:
        raise SystemExit(f"Hindi brand must be 1, 2, 3 or 4, not {value!r}")
    return int(number.group(1))


def english_brand(english: str) -> int:
    """REMOTION_BRAND of the English video; 1, the default, when it sets none."""
    path = os.path.join(english_remotion(english), ".env")
    return env_brand(path) or 1


def env_brand(path: str) -> int | None:
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        found = re.search(r"^REMOTION_BRAND=[\"']?([1234])", f.read(), re.M)
    return int(found.group(1)) if found else None


def hindi_brand(twin: str) -> int:
    """The Hindi video's brand: the line in the twin's script.md, else the English one's, else the English brand."""
    english = english_of(twin)
    for project in (twin, english):
        path = os.path.join(project, "script.md")
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                brand = hindi_brand_in(f.read())
            if brand:
                return brand
    return english_brand(english)
