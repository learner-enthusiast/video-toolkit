#!/usr/bin/env python3
"""Job results from work/jobs/.

job_report.py <NN-job.status>   compact JSON for one finished job (exit 0 when done)
job_report.py <jobs dir>        one summary table for a whole batch, laned or not (exit 0 when all done)
"""
import argparse
import json
import os
import re
import sys
import time


def parse_status(path: str) -> dict:
    data = {"job": os.path.basename(path).replace(".status", ""), "status": "unknown"}
    if not os.path.isfile(path):
        data["status"] = "missing"
        return data
    with open(path) as f:
        text = f.read()
    for line in text.splitlines():
        if line.startswith("log_tail<<"):
            break
        if line.startswith("state="):
            value = line.split("=", 1)[1].strip()
            data["status"] = value if value in ("done", "skipped") else "failed"
        elif line.startswith("exit=") and line[5:].strip().lstrip("-").isdigit():
            data["exit_code"] = int(line.split("=", 1)[1])
        elif line.startswith("seconds="):
            data["duration_seconds"] = int(line.split("=", 1)[1])
        elif line.startswith("output="):
            data["output"] = line.split("=", 1)[1]
        elif line.startswith(("lane=", "started=", "waited=")):
            key, value = line.split("=", 1)
            data[key] = int(value) if key == "waited" and value.isdigit() else value
    if data["status"] == "skipped":
        data["summary"] = text.split("log_tail<<", 1)[-1].strip()[:200]
        return data
    log_path = path.replace(".status", ".log")
    if os.path.isfile(log_path):
        data["log"] = log_path
        with open(log_path, errors="replace") as f:
            tail = f.readlines()[-40:]
        joined = "".join(tail)
        for pat in [
            r"(CUDA out of memory)",
            r"(error)",
            r"(Error:)",
            r"(failed)",
        ]:
            m = re.search(pat, joined, re.I)
            if m:
                data["summary"] = m.group(1)[:200]
                break
        if "summary" not in data:
            data["summary"] = tail[-1].strip()[:200] if tail else ("ok" if data["status"] == "done" else "no output")
    return data


def table(jobs_dir: str) -> int:
    rows = [parse_status(os.path.join(jobs_dir, n)) for n in sorted(os.listdir(jobs_dir)) if n.endswith(".status")]
    if not rows:
        print(f"no .status files in {jobs_dir}")
        return 1
    head = ("job", "lane", "state", "exit", "secs", "waited", "summary")
    cells = [(r["job"], r.get("lane", "-"), r["status"], str(r.get("exit_code", "-")),
              str(r.get("duration_seconds", "-")), str(r.get("waited", "-")), r.get("summary", "")[:70])
             for r in rows]
    widths = [max(len(c[k]) for c in cells + [head]) for k in range(len(head) - 1)]
    for c in [head] + cells:
        print("  ".join(v.ljust(w) for v, w in zip(c, widths)) + "  " + c[-1])
    return 0 if all(r["status"] == "done" for r in rows) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("status_file", help="work/jobs/NN-job.status, or work/jobs/ for one table")
    ap.add_argument("--json", action="store_true", default=True)
    args = ap.parse_args()
    if os.path.isdir(args.status_file):
        sys.exit(table(args.status_file))
    json.dump(parse_status(args.status_file), sys.stdout, indent=2)
    sys.stdout.write("\n")
    sys.exit(0 if parse_status(args.status_file).get("status") == "done" else 1)


if __name__ == "__main__":
    main()