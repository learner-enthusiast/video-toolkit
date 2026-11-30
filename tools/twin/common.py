"""Paths and facts shared by the Hindi twin tools (pipeline/hindi-twin.md)."""
from __future__ import annotations

import glob
import os
import re

from tools import project_state as pst

SUFFIX = "-hi"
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


def english_main(english: str) -> str | None:
    """The delivered English main video: out/<stem>_9x16.mp4 (not the trailer)."""
    found = sorted(p for p in glob.glob(os.path.join(english, "out", "*_9x16.mp4"))
                   if not p.endswith("_trailer_9x16.mp4"))
    return found[0] if len(found) == 1 else None


def twin_stem(english: str) -> str | None:
    main = english_main(english)
    return os.path.basename(main)[: -len("_9x16.mp4")] + SUFFIX if main else None


def twin_deliverables(english: str) -> list[str] | None:
    """The only four files a twin ships."""
    stem = twin_stem(english)
    return [f"{stem}_9x16.mp4", f"{stem}_9x16.srt", f"{stem}_trailer_9x16.mp4", f"{stem}_trailer_9x16.srt"] if stem else None


def hindi_brand_in(text: str) -> int | None:
    """The `Hindi brand: <1|2|3>` line of a prompt or script.md. None if absent or still the template's <...>."""
    found = HINDI_BRAND.search(text)
    value = found.group(1).strip() if found else ""
    if not value or value.startswith("<"):
        return None
    number = re.match(r"([123])(?![\w.|/])(?!\s*[|,/])", value)
    if not number:
        raise SystemExit(f"Hindi brand must be 1, 2 or 3, not {value!r}")
    return int(number.group(1))


def english_brand(english: str) -> int:
    """REMOTION_BRAND of the English video; 1, the default, when it sets none."""
    path = os.path.join(english, "work", "remotion", ".env")
    return env_brand(path) or 1


def env_brand(path: str) -> int | None:
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        found = re.search(r"^REMOTION_BRAND=[\"']?([123])", f.read(), re.M)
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
