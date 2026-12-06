#!/usr/bin/env python3
"""Write config/machine.json: what this machine can run side by side (pipeline/delegation.md §5).

usage: machine_probe.py [--out PATH] [--force]
       machine_probe.py --get KEY DEFAULT   (prints the value, or DEFAULT without a file or key)
batch.sh runs it the first time it finds no machine.json. MACHINE_JSON overrides the path.
A formula, no benchmark: remotion_concurrency = max(2, min(cores/2, floor((ram_gb - 3) / 1.5))).
nvenc_beside_render starts false (safe); switch it on by hand once an encode beside a render is proven.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def machine_path():
    return os.environ.get("MACHINE_JSON") or os.path.join(ROOT, "config", "machine.json")


def ram_gb():
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemTotal:"):
                return round(int(line.split()[1]) / 1024 / 1024, 1)
    return 0.0


def gpu():
    smi = shutil.which("nvidia-smi")
    if not smi:
        return None, 0.0
    # every GPU command goes through gpu-run (CLAUDE.md, GPU)
    cmd = ([shutil.which("gpu-run")] if shutil.which("gpu-run") else []) + [
        smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip().splitlines()
        name, mib = (x.strip() for x in out[0].split(",")[:2])
        return name, round(float(mib) / 1024, 1)
    except (OSError, subprocess.SubprocessError, IndexError, ValueError):
        return None, 0.0


def probe():
    cores = os.cpu_count() or 1
    ram = ram_gb()
    name, vram = gpu()
    conc = max(2, min(cores // 2, math.floor((ram - 3) / 1.5)))
    return {"cores": cores, "ram_gb": ram, "vram_gb": vram, "gpu_name": name,
            "remotion_concurrency": conc, "nvenc_beside_render": False}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=machine_path())
    ap.add_argument("--force", action="store_true", help="overwrite an existing file")
    ap.add_argument("--get", nargs=2, metavar=("KEY", "DEFAULT"))
    args = ap.parse_args()
    if args.get:
        key, default = args.get
        try:
            with open(args.out) as f:
                value = json.load(f).get(key, default)
        except (OSError, ValueError):
            value = default
        print(str(value).lower() if isinstance(value, bool) else value)
        return 0
    if os.path.exists(args.out) and not args.force:
        print(f"{args.out} exists (--force to rewrite)")
        return 0
    data = probe()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = args.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(tmp, args.out)
    print(f"wrote {args.out}: {json.dumps(data)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
