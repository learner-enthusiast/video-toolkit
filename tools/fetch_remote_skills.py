#!/usr/bin/env python3
"""Download the unedited hosted skills and code listed in skills-remote.json (SKILLS.md).

Each item is a shallow fetch of one pinned commit; only the listed paths are copied, and their
content hash must match the manifest. Safe to re-run: matching paths are skipped without network.
Local files that differ are never overwritten without --force.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

TOOLKIT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MANIFEST = "skills-remote.json"
FIELDS = ("name", "repo", "commit", "license", "target", "take")
SKIP = {".git", "__pycache__"}


class FetchError(Exception):
    pass


def inside(base: str, rel: str) -> str:
    """base/rel, refusing absolute paths and anything that climbs out of base."""
    path = os.path.normpath(os.path.join(base, rel))
    if os.path.isabs(rel) or (path != base and not path.startswith(base + os.sep)):
        raise FetchError(f"unsafe path {rel!r}")
    return path


def load(root: str) -> list:
    with open(os.path.join(root, MANIFEST), encoding="utf-8") as f:
        items = json.load(f)["items"]
    for item in items:
        missing = [k for k in FIELDS if not item.get(k)]
        if missing:
            raise FetchError(f"{item.get('name', '?')}: missing {', '.join(missing)}")
    return items


def files_under(path: str):
    """Every file under path (or path itself), refusing symlinks."""
    if os.path.islink(path):
        raise FetchError(f"symlink not allowed: {path}")
    if os.path.isfile(path):
        yield path
        return
    for name in sorted(os.listdir(path)):
        if name not in SKIP and not name.endswith(".pyc"):
            yield from files_under(os.path.join(path, name))


def destinations(item: dict, base: str) -> list:
    """(upstream path, destination under base) for each entry of `take`."""
    target = inside(base, item["target"])
    return [(t["from"], inside(target, t["as"])) for t in item["take"]]


def tree_hash(item: dict, base: str) -> str:
    """One sha256 over the names and bytes of everything the item takes, as laid out under base."""
    digest = hashlib.sha256()
    found = sorted(f for _, dest in destinations(item, base) for f in files_under(dest))
    for path in found:
        with open(path, "rb") as f:
            data = hashlib.sha256(f.read()).hexdigest()
        digest.update(f"{os.path.relpath(path, base)}\0{data}\n".encode())
    return digest.hexdigest()


def state(item: dict, root: str) -> str:
    """ok | missing | differs"""
    present = [os.path.lexists(dest) for _, dest in destinations(item, root)]
    if not any(present):
        return "missing"
    if all(present) and tree_hash(item, root) == item.get("sha256"):
        return "ok"
    return "differs"


def git(cwd: str, *args: str) -> str:
    run = subprocess.run(["git", "-c", "core.autocrlf=false", *args], cwd=cwd, capture_output=True, text=True)
    if run.returncode:
        raise FetchError(f"git {args[0]} failed: {run.stderr.strip()}")
    return run.stdout.strip()


def stage(item: dict, tmp: str) -> str:
    """Fetch the pinned commit and lay the taken paths out under a staging root."""
    clone, out = os.path.join(tmp, "clone"), os.path.join(tmp, "out")
    os.makedirs(clone)
    git(clone, "init", "-q")
    git(clone, "fetch", "-q", "--depth", "1", item["repo"], item["commit"])
    git(clone, "checkout", "-q", "FETCH_HEAD")
    if git(clone, "rev-parse", "HEAD") != item["commit"]:
        raise FetchError("fetched commit is not the pinned one (pin the full 40-character hash)")
    for source, dest in destinations(item, out):
        src = inside(clone, source)
        if not os.path.exists(src):
            raise FetchError(f"{source!r} is not in the pinned commit")
        for path in files_under(src):
            to = dest if path == src else os.path.join(dest, os.path.relpath(path, src))
            os.makedirs(os.path.dirname(to), exist_ok=True)
            shutil.copy2(path, to)
    return out


def fetch(item: dict, root: str, force: bool = False) -> str:
    before = state(item, root)
    if before == "ok":
        return "ok"
    if before == "differs" and not force:
        raise FetchError("local files differ from the pin. If you edited them, vendor the item in git (SKILLS.md); "
                         "to replace them, re-run with --force")
    with tempfile.TemporaryDirectory() as tmp:
        out = stage(item, tmp)
        got = tree_hash(item, out)
        if got != item.get("sha256"):
            raise FetchError(f"content hash mismatch: manifest {item.get('sha256')}, downloaded {got}")
        for (_, staged), (_, dest) in zip(destinations(item, out), destinations(item, root)):
            if os.path.isdir(dest) and not os.path.islink(dest):
                shutil.rmtree(dest)
            elif os.path.lexists(dest):
                os.remove(dest)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.move(staged, dest)
    if state(item, root) != "ok":
        raise FetchError("verification failed after copying")
    return "downloaded"


def main(argv=None, root: str = TOOLKIT) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help="items to handle (default: all)")
    ap.add_argument("--check", action="store_true", help="report only; download nothing")
    ap.add_argument("--force", action="store_true", help="replace local files that differ from the pin")
    ap.add_argument("--hash", action="store_true", help="print the sha256 of the pinned download (new or bumped pin)")
    args = ap.parse_args(argv)
    items = load(root)
    unknown = set(args.names) - {i["name"] for i in items}
    if unknown:
        ap.error(f"unknown item(s): {', '.join(sorted(unknown))}")
    failed = []
    for item in items:
        if args.names and item["name"] not in args.names:
            continue
        try:
            if args.hash:
                with tempfile.TemporaryDirectory() as tmp:
                    result = tree_hash(item, stage(item, tmp))
            elif args.check:
                result = state(item, root)
                if result != "ok":
                    failed.append(item["name"])
            else:
                result = fetch(item, root, args.force)
            print(f"{item['name']}: {result}")
        except (FetchError, OSError) as error:
            failed.append(item["name"])
            print(f"FAILED {item['name']}: {error}", file=sys.stderr)
    if failed:
        print(f"remote skills not ready: {', '.join(failed)}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
