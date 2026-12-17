#!/usr/bin/env python3
"""Set up Codex for autopilot failover on this machine (pipeline/provider-failover.md → Setup). Re-runnable.

usage: vt-python tools/codex_setup.py [--check]

1. Copies config/codex/autopilot.config.toml to ~/.codex/autopilot.config.toml (the profile autopilot uses).
2. Exposes every .claude/skills/<name> to Codex as a symlink .agents/skills/<name> (no copies; .agents/ is
   gitignored). An old real copy there is replaced by the link.
3. Checks .codex/rules/autopilot.rules is in step with .claude/settings.json, and that the models exist.
The hooks in .codex/hooks.json need trusting once by hand: start `codex` in the toolkit and run /hooks.
"""
from __future__ import annotations

import filecmp
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROFILE_SRC = os.path.join(ROOT, "config", "codex", "autopilot.config.toml")
PROFILE_DST = os.path.expanduser("~/.codex/autopilot.config.toml")
SKILLS_SRC = os.path.join(ROOT, ".claude", "skills")
SKILLS_DST = os.path.join(ROOT, ".agents", "skills")


def link_skills(check: bool) -> list[str]:
    """Problems ([] when every skill is linked)."""
    problems = []
    if not check:
        os.makedirs(SKILLS_DST, exist_ok=True)
    for name in sorted(os.listdir(SKILLS_SRC)):
        if not os.path.isfile(os.path.join(SKILLS_SRC, name, "SKILL.md")):
            continue
        dst, target = os.path.join(SKILLS_DST, name), os.path.join("..", "..", ".claude", "skills", name)
        if os.path.islink(dst) and os.readlink(dst) == target:
            continue
        if check:
            problems.append(f".agents/skills/{name} is not a link to .claude/skills/{name}")
            continue
        if os.path.islink(dst) or os.path.isfile(dst):
            os.remove(dst)
        elif os.path.isdir(dst):
            shutil.rmtree(dst)   # an old copy (approved 2026-12-17): the link replaces it
        os.symlink(target, dst)
    for name in sorted(os.listdir(SKILLS_DST)) if os.path.isdir(SKILLS_DST) else []:
        if not os.path.exists(os.path.join(SKILLS_SRC, name)):
            problems.append(f".agents/skills/{name} has no .claude/skills source")
    return problems


def main(argv=None) -> int:
    check = "--check" in (argv if argv is not None else sys.argv[1:])
    problems = []
    same = os.path.isfile(PROFILE_DST) and filecmp.cmp(PROFILE_SRC, PROFILE_DST, shallow=False)
    if not same:
        if check:
            problems.append("~/.codex/autopilot.config.toml differs from config/codex/autopilot.config.toml")
        else:
            os.makedirs(os.path.dirname(PROFILE_DST), exist_ok=True)
            shutil.copyfile(PROFILE_SRC, PROFILE_DST)
            print("installed ~/.codex/autopilot.config.toml")
    problems += link_skills(check)
    for cmd in (["tools/codex_rules.py", "--check"], ["tools/model_verify.py", "--codex"]):
        r = subprocess.run([sys.executable, *cmd], cwd=ROOT, capture_output=True, text=True)
        if r.returncode:
            problems.append(f"{' '.join(cmd)}: {(r.stdout + r.stderr).strip()[-300:]}")
    for p in problems:
        print(f"✖ {p}")
    print("Codex setup OK" if not problems else f"{len(problems)} problem(s)")
    print("Hooks: start `codex` in the toolkit once and trust .codex/hooks.json with /hooks.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
