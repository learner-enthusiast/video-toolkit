#!/usr/bin/env python3
"""Where a twin's deliverables and the thumbnail sets go (pipeline/hindi-twin.md, pipeline/thumbnail.md).

usage: vt-python tools/twin/outputs.py <project>              print the paths (a twin, or its English project)
       vt-python tools/twin/outputs.py <twin> split-covers    different Hindi brand: move loose English covers
                                                              into out/thumbnail/english/ (logged in both)
       tools/twin/outputs.py <work-dir> render <name> ...     for render_chain.sh: for a twin, claim and print
                                                              one path per output name; else print nothing
Exit 1 = a target exists that the twin did not write: stop and tell me.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from tools.twin import common  # noqa: E402


def render_targets(work_dir: str, names: list[str]) -> list[str]:
    twin = common.project_of(work_dir)
    if not common.is_twin(twin):
        return []
    kinds = ["trailer" if "trailer" in n.lower() else "main" for n in names]
    if len(set(kinds)) != len(kinds):
        raise SystemExit(f"a twin delivers one main and one trailer, got outputs {', '.join(names)}")
    return common.claim(twin, kinds)


def describe(project: str) -> list[str]:
    twin = common.is_twin(project)
    english = common.english_of(project) if twin else os.path.normpath(project)
    differ = common.brands_differ(project)
    lines = [f"brands: {'different' if differ else 'same'}"]
    if twin:
        lines += [f"{kind}: {common.hindi_out(english, kind)}" for kind in common.twin_kinds(english)]
    for lang in common.COVER_LANGS:
        lines.append(f"{lang} covers: {common.cover_dir(english, lang, differ)}/ · export {common.cover_export(english, lang, differ)}")
    return lines


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) == 1:
        print("\n".join(describe(args[0])))
    elif len(args) == 2 and args[1] == "split-covers":
        if not common.is_twin(args[0]):
            raise SystemExit(f"{args[0]} is not a twin")
        moved = common.split_covers(args[0])
        for src, to in moved:
            print(f"MOVED {src} -> {to}")
        print(f"{len(moved)} English cover item(s) moved: tell me" if moved else "nothing to move")
    elif len(args) >= 3 and args[1] == "render":
        for path in render_targets(args[0], args[2:]):
            print(os.path.abspath(path))
    else:
        raise SystemExit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
