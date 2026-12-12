#!/usr/bin/env python3
"""Download one source file (a PDF, an image, a dataset) into a project's work/captures/downloads/, nowhere else.

A headless stage may run this without an approval (`python3 tools/*` is allowed in .claude/settings.json); `curl`
and `wget` stay unapproved because they can write anywhere. Pages are captured with capture_sources.mjs (PDFs
included); this is for a file a beat needs that is not a page capture. pipeline/web-capture.md.

usage: python3 tools/fetch_source.py projects/<name> <https url> [--name <file name>]
prints the saved path; records url, bytes, sha256, content type and time in downloads/index.json.
exit 0 saved · 1 the server refused or the download failed · 2 bad arguments (not http(s), not a project, bad name)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

MAX_BYTES = 200 * 1024 * 1024
AGENT = "video-toolkit-fetch/1.0"     # generic: never the user's name or address
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$")


def destination(project: str, url: str, name: str | None) -> str:
    project = os.path.abspath(project)
    if os.path.basename(os.path.dirname(project)) != "projects" or not os.path.isdir(project):
        raise ValueError(f"{project} is not a projects/<name> folder")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"only http(s) URLs: {url}")
    name = name or os.path.basename(parsed.path) or "download"
    if not NAME.match(name) or name in (".", "..") or name == "index.json":
        raise ValueError(f"bad file name {name!r}: letters, digits, . _ - only")
    return os.path.join(project, "work", "captures", "downloads", name)


def fetch(url: str, path: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    digest, size = hashlib.sha256(), 0
    tmp = path + ".part"
    with urllib.request.urlopen(req, timeout=60) as res, open(tmp, "wb") as out:
        ctype = res.headers.get("Content-Type")
        while chunk := res.read(1 << 16):
            size += len(chunk)
            if size > MAX_BYTES:
                raise ValueError(f"over {MAX_BYTES // (1024 * 1024)} MB")
            digest.update(chunk)
            out.write(chunk)
    os.replace(tmp, path)
    return {"url": url, "file": os.path.basename(path), "bytes": size, "sha256": digest.hexdigest(),
            "content_type": ctype, "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("url")
    ap.add_argument("--name")
    args = ap.parse_args(argv)
    try:
        path = destination(args.project, args.url, args.name)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        record = fetch(args.url, path)
    except (urllib.error.URLError, ValueError, OSError) as exc:
        if os.path.exists(path + ".part"):
            os.remove(path + ".part")
        code = getattr(exc, "code", None)
        print(f"download failed{f' (HTTP {code})' if code else ''}: {exc}", file=sys.stderr)
        return 1
    index = os.path.join(os.path.dirname(path), "index.json")
    entries = []
    if os.path.isfile(index):
        with open(index, encoding="utf-8") as f:
            entries = [e for e in json.load(f) if e.get("file") != record["file"]]
    with open(index, "w", encoding="utf-8") as f:
        json.dump(entries + [record], f, indent=1)
        f.write("\n")
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
