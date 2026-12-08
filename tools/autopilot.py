#!/usr/bin/env python3
"""Autopilot: run a whole edit, stage by stage, with fresh headless Claude sessions (pipeline/autopilot.md).

usage: tools/autopilot.py projects/<name> [--prompt projects/<name>/editing-prompt.md] [--dry-run]

Plain code, no model of its own: it reads project-state.json, runs the next stage with
`claude -p … --output-format json`, reads the stage's last status line, runs batches and gates itself,
and stops only at a gate that needs the user or on FAIL. Re-running it resumes; nothing finished repeats.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import select
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools import project_state as pst  # noqa: E402
from tools.project_log_lock import project_log_lock  # noqa: E402

EN_STAGES = ("prep", "cut", "compose", "deliver")
TWIN_STAGES = ("hindi-h1", "hindi-h2")
LABEL = {"prep": "1 · Prep", "cut": "2 · Cut", "compose": "3 · Compose", "deliver": "4 · Deliver",
         "hindi-h1": "H1 · Prep + Cut (pipeline/hindi-twin.md)",
         "hindi-h2": "H2 · Map, render, deliver (pipeline/hindi-twin.md)"}
TOOLS = os.path.dirname(os.path.abspath(__file__))
SYNC_STAGES = ("deliver", "hindi-h2")
STATUS = re.compile(r"^\W*(STAGE_DONE|WAIT_BATCH|GATE|CONTINUE|FAIL)\b[ \t:]*(.*)$", re.M)
INLINE = re.compile(r"\b(STAGE_DONE|WAIT_BATCH|GATE|CONTINUE|FAIL)\b[ \t:]*(.*)$")
LIMIT = re.compile(r"usage limit|rate limit|limit reached|hit your (?:usage )?limit|\b429\b|overloaded", re.I)
MOTION_WAIT = 600          # seconds before the motion tests auto-approve
LIMIT_RETRY = 1800         # usage limit with no reset time: retry every 30 min
MAX_CONTINUES = 3          # runs in a row without progress before it stops
CONTRACT = ("End your last message with exactly one status line: STAGE_DONE · WAIT_BATCH <batch file> [--then-next] · "
            "GATE rough_cut <cut transcript> <rough cut video> · GATE motion <clip> <clip> <clip> · CONTINUE · "
            "FAIL <reason>.")


# ---------- small helpers ----------

def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def rel(path: str) -> str:
    return os.path.relpath(path, ROOT)


def twin_of(project: str) -> str:
    return os.path.normpath(project) + "-hi"


def has_hindi(project: str) -> bool:
    """A Hindi recording exists: the twin folder, or a Hindi-named file in the English raw/."""
    if os.path.isdir(twin_of(project)):
        return True
    raw = os.path.join(project, "raw")
    names = os.listdir(raw) if os.path.isdir(raw) else []
    return any(re.search(r"(hindi|(^|[-_.])hi[-_.])", n, re.I) for n in names)


def plan(project: str) -> list[tuple[str, str]]:
    steps = [(project, s) for s in EN_STAGES]
    if has_hindi(project):
        steps += [(twin_of(project), s) for s in TWIN_STAGES]
    return steps


def routing() -> dict:
    with open(os.path.join(ROOT, "config", "model-routing.json")) as f:
        return json.load(f)


def model_for(stage: str) -> tuple[str, str | None]:
    cfg = routing()
    tier = cfg.get("autopilot", {}).get("stages", {}).get(stage, "production")
    model = cfg["models"][tier]
    return model["id"], model.get("default_effort")


class Pilot:
    def __init__(self, project: str, prompt: str | None, dry: bool):
        self.project = os.path.normpath(project)
        self.prompt_file = prompt
        self.dry = dry
        self.dir = os.path.join(self.project, "work", "autopilot")
        self.bg: dict[str, subprocess.Popen] = {}

    # ---------- state (in the English project's project-state.json) ----------

    def load(self) -> dict:
        st = pst.load_state(self.project)
        ap = st.get("autopilot")
        if ap is None:
            ap = {"done": self.infer_done(st), "batches": {}, "pending": None, "decisions": [],
                  "started": now()}
        ap.setdefault("decisions", [])
        ap.setdefault("batches", {})
        return ap

    def save(self, ap: dict) -> None:
        if self.dry:
            return
        with project_log_lock(self.project):
            st = pst.load_state(self.project)
            st["autopilot"] = ap
            pst.save_state(self.project, st)

    def infer_done(self, st: dict) -> list[str]:
        """Stages already finished before autopilot first ran, from project-state.json and log.md."""
        done = []
        if st.get("status") not in (None, "not_started") and st.get("stage") in EN_STAGES:
            done = list(EN_STAGES[:EN_STAGES.index(st["stage"])])
        if self.final_passed(self.project):
            done = list(EN_STAGES)
            if self.final_passed(twin_of(self.project)):
                done += list(TWIN_STAGES)
        return done

    @staticmethod
    def final_passed(project: str) -> bool:
        log = os.path.join(project, "log.md")
        if not os.path.isfile(log):
            return False
        with open(log, encoding="utf-8") as f:
            found = re.findall(r"^\*\*Final QA:\*\*\s*(pass|fail)", f.read(), re.M)
        return bool(found) and found[-1] == "pass"

    # ---------- output ----------

    def log(self, stage: str, status: str, seconds: float = 0, usage: dict | None = None, cost=None) -> None:
        u = usage or {}
        line = (f"{now()} {stage:<9} {status[:120]:<40} {seconds:7.0f}s "
                f"in={u.get('input_tokens', 0)} out={u.get('output_tokens', 0)} "
                f"cache_w={u.get('cache_creation_input_tokens', 0)} cache_r={u.get('cache_read_input_tokens', 0)}"
                + (f" cost=${cost:.2f}" if isinstance(cost, (int, float)) else ""))
        print(line, flush=True)
        if not self.dry:
            os.makedirs(self.dir, exist_ok=True)
            with open(os.path.join(self.dir, "log.txt"), "a", encoding="utf-8") as f:
                f.write(line + "\n")

    def notify(self, title: str, body: str) -> None:
        print(f"\a\n=== {title} ===\n{body}\n", flush=True)
        if shutil.which("notify-send"):
            subprocess.run(["notify-send", "-u", "critical", f"Autopilot: {title}", body[:400]],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    def decide(self, ap: dict, text: str) -> None:
        ap["decisions"].append(f"{now()[:16]} {text}")
        self.save(ap)

    def summary(self, ap: dict, ending: str) -> None:
        top, rest = [], []
        for proj in (self.project, twin_of(self.project)):
            path = os.path.join(proj, "work", "autopilot", "flags.md")
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            (top if line.lstrip("- ").startswith("!") else rest).append(line.rstrip())
        tokens = {"in": 0, "out": 0}
        logf = os.path.join(self.dir, "log.txt")
        if os.path.isfile(logf):
            with open(logf, encoding="utf-8") as f:
                for line in f:
                    for key in tokens:
                        m = re.search(rf"\b{key}=(\d+)", line)
                        tokens[key] += int(m.group(1)) if m else 0
        out = [f"# Autopilot summary: {os.path.basename(self.project)}", "", f"**{ending}** ({now()})", ""]
        if top:
            out += ["## Flagged beats (look first)", *top, ""]
        out += ["## Auto-decisions", *(f"- {d}" for d in ap["decisions"] or ["none"]), ""]
        out += ["## Flags from the stages", *(rest or ["- none"]), ""]
        out += [f"Stages done: {', '.join(ap['done']) or 'none'} · tokens in {tokens['in']} / out {tokens['out']}"
                f" · step log: `{rel(logf)}`"]
        text = "\n".join(out) + "\n"
        if not self.dry:
            os.makedirs(self.dir, exist_ok=True)
            with open(os.path.join(self.dir, "summary.md"), "w", encoding="utf-8") as f:
                f.write(text)
        print("\n" + text, flush=True)

    # ---------- Claude runs ----------

    def stage_prompt(self, project: str, stage: str, ap: dict, extra: str = "") -> str:
        if stage in TWIN_STAGES:
            head = (f"Autopilot run of the Hindi twin {rel(project)} (English: {rel(self.project)}), session "
                    f"{LABEL[stage]}.")
        else:
            head = f"Autopilot run of Stage {LABEL[stage]} for {rel(project)}."
        text = (f"{head} Follow `pipeline/stages.md` and `pipeline/autopilot.md`; start from the latest "
                f"`### Handoff` in its log.md. Nobody is watching: never ask; decide, log and flag. {CONTRACT}")
        first = plan(self.project)[0][1]
        if stage == first and not ap["done"] and self.prompt_file and os.path.isfile(self.prompt_file):
            with open(self.prompt_file, encoding="utf-8") as f:
                text += f"\n\nThe editing prompt ({rel(self.prompt_file)}):\n\n{f.read()}"
        if extra:
            text += f"\n\n{extra}"
        return text

    def run_claude(self, project: str, stage: str, prompt: str) -> tuple[str, str]:
        """Run one headless session; wait out usage limits. Returns (status, argument)."""
        model, effort = model_for(stage)
        cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "json",
               "--permission-mode", "acceptEdits"]
        if effort:
            cmd += ["--effort", effort]
        crashes = 0
        while True:
            t0 = time.time()
            proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            secs = time.time() - t0
            data = {}
            for line in reversed(proc.stdout.strip().splitlines()):
                try:
                    data = json.loads(line)
                    break
                except json.JSONDecodeError:
                    continue
            result = str(data.get("result") or "")
            failed = proc.returncode != 0 or data.get("is_error") or not data
            if failed and LIMIT.search(result + proc.stderr + proc.stdout[-2000:]):
                wait = self.reset_wait(result + " " + proc.stderr)
                self.log(stage, f"usage limit: waiting {wait // 60} min", secs, data.get("usage"))
                time.sleep(wait)
                prompt = prompt.split("\n\n(Retry", 1)[0] + (
                    "\n\n(Retry after a usage limit: an earlier run of this step may have done part of it; check "
                    "log.md and work/ before redoing anything.)")
                cmd[2] = prompt
                continue
            m = self.parse_status(result)
            if failed and m is None:
                crashes += 1
                self.log(stage, f"claude exited {proc.returncode} without a status", secs, data.get("usage"))
                if crashes >= 2:
                    tail = (proc.stderr or result or proc.stdout)[-300:].strip()
                    return "FAIL", f"claude -p failed twice: {tail}"
                continue
            status, arg = (m.group(1), m.group(2).strip().rstrip(".")) if m else ("CONTINUE", "no status line")
            self.log(stage, f"{status} {arg}".strip(), secs, data.get("usage"), data.get("total_cost_usd"))
            return status, arg

    @staticmethod
    def parse_status(result: str):
        """The status: on the last non-empty line (even mid-line), else the last line that starts with one."""
        lines = [line for line in result.strip().splitlines() if line.strip()]
        m = INLINE.search(lines[-1].replace("`", "").replace("*", "")) if lines else None
        if m:
            return m
        for m in STATUS.finditer(result.replace("`", "")):
            pass
        return m

    @staticmethod
    def reset_wait(text: str) -> int:
        m = re.search(r"\|(\d{10})\b", text) or re.search(r"reset[^0-9]{0,20}(\d{10})\b", text)
        if m:
            return max(60, int(m.group(1)) - int(time.time()) + 60)
        m = re.search(r"resets?\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*([ap]m)", text, re.I)
        if m:
            hour = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
            t = datetime.now().replace(hour=hour, minute=int(m.group(2) or 0), second=0, microsecond=0)
            if t <= datetime.now():
                t += timedelta(days=1)
            return int((t - datetime.now()).total_seconds()) + 60
        return LIMIT_RETRY

    # ---------- batches ----------

    def resolve(self, project: str, path: str) -> str:
        for base in ("", ROOT, project, os.path.join(project, "work")):
            cand = os.path.normpath(os.path.join(base, path)) if base else path
            if os.path.isfile(cand):
                return os.path.abspath(cand)
        return os.path.abspath(os.path.join(project, "work", path))

    def batch(self, ap: dict, project: str, stage: str, path: str, background: bool) -> str | None:
        """Run (or wait for) a batch. Returns the context for the continuation run, None if running in background."""
        if not os.path.isfile(path):
            return f"WAIT_BATCH named {rel(path)}, which does not exist. Write it, then yield again."
        with open(path, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()[:16]
        rec = ap["batches"].get(path, {})
        jobs = os.path.dirname(path)
        if rec.get("sha") == sha and rec.get("rc") == 0:
            self.log(stage, f"batch {rel(path)} already done")
        else:
            same = rec.get("sha") == sha
            # fails count per batch file, edits included, so "fails twice" always ends a loop
            rec = {"sha": sha, "fails": rec.get("fails", 0),
                   "pid": rec.get("pid") if same else None, "rc": rec.get("rc") if same else None}
            proc = self.bg.get(path)
            launched = bool(rec["pid"]) and rec["rc"] is None   # started earlier, result not read yet
            if proc is None and not launched:
                proc = subprocess.Popen(["bash", os.path.join(ROOT, "tools", "jobs", "batch.sh"), path], cwd=ROOT,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                self.bg[path] = proc
                rec.update({"pid": proc.pid, "rc": None, "started": now()})
                ap["batches"][path] = rec
                self.save(ap)
                self.log(stage, f"batch {rel(path)} started" + (" (background)" if background else ""))
            if background:
                return None
            rc = self.wait_batch(path, rec, proc)
            if rc == 3 and proc is not None:   # another batch holds this folder: wait, then run ours
                time.sleep(60)
                rec["pid"] = None
                self.bg.pop(path, None)
                return self.batch(ap, project, stage, path, background)
            rec.update({"rc": rc, "finished": now(), "pid": None})
            if rc != 0:
                rec["fails"] = rec.get("fails", 0) + 1
            ap["batches"][path] = rec
            self.save(ap)
            self.log(stage, f"batch {rel(path)} exit {rc}")
        report = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "job_report.py"), jobs],
                                capture_output=True, text=True).stdout[-4000:]
        rec = ap["batches"][path]
        if rec.get("rc") == 0:
            return f"The batch {rel(path)} finished. Its job_report.py table:\n{report}"
        if rec.get("fails", 0) >= 2:
            return f"FAILED_TWICE {rel(path)}"
        return (f"The batch {rel(path)} FAILED (first failure; a second one stops autopilot). Diagnose from the "
                f"failed job's .log, fix the cause, and yield WAIT_BATCH again. job_report.py:\n{report}")

    @staticmethod
    def alive(pid: int) -> bool:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def wait_batch(self, path: str, rec: dict, proc: subprocess.Popen | None) -> int:
        if proc is None:
            proc = self.bg.get(path)
        if proc is not None:
            return proc.wait()
        while rec.get("pid") and self.alive(rec["pid"]):   # started by an earlier autopilot run
            time.sleep(30)
        report = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "job_report.py"),
                                 os.path.dirname(path)], capture_output=True, text=True)
        return report.returncode

    # ---------- gates ----------

    def reply_file(self) -> str:
        return os.path.join(self.dir, "reply.txt")

    def wait_reply(self, timeout: float | None) -> str | None:
        """A reply typed in this terminal or written to work/autopilot/reply.txt; None on timeout."""
        end = None if timeout is None else time.time() + timeout
        path = self.reply_file()
        print(f"Reply here, or write {rel(path)}: 'ok' approves; anything else is a change note."
              + ("" if timeout is None else f" Auto-OK in {int(timeout // 60)} min."), flush=True)
        while end is None or time.time() < end:
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    text = f.read().strip()
                os.replace(path, path.replace(".txt", f"-{int(time.time())}.done"))
                if text:
                    return text
            if sys.stdin and sys.stdin.isatty():
                ready, _, _ = select.select([sys.stdin], [], [], 5)
                if ready:
                    text = sys.stdin.readline().strip()
                    if text:
                        return text
            else:
                time.sleep(5)
        return None

    @staticmethod
    def is_ok(reply: str) -> bool:
        return bool(re.match(r"^\s*(ok|okay|yes|approved?|go)\b[\s.!,]*$", reply, re.I))

    def cut_failure(self, project: str) -> str | None:
        """Cut picture, cut voice and EDL must be the same length before Compose starts."""
        proc = subprocess.run(["vt-python", os.path.join(TOOLS, "cut", "check_cut.py"), "--work",
                               os.path.join(project, "work")], capture_output=True, text=True)
        return None if proc.returncode == 0 else (proc.stdout + proc.stderr).strip()[-600:]

    def sync_failures(self, project: str) -> list[str]:
        """Lip sync of the delivered videos. A failure stops autopilot: it is never a flag."""
        proc = subprocess.run(["vt-python", os.path.join(TOOLS, "qa", "av_sync.py"), "--project", project],
                              capture_output=True, text=True)
        if proc.returncode == 0:
            return []
        lines = [x for x in proc.stdout.splitlines() if x.startswith("A/V sync FAIL")]
        return lines or [f"A/V sync FAIL: the check could not run: {proc.stderr.strip()[-400:]}"]

    def approve(self, project: str, key: str, note: str) -> None:
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "project_state.py"), "record-approval",
                        project, key, "approved", "--note", note], check=False, capture_output=True)

    def gate(self, ap: dict, project: str, stage: str, arg: str) -> tuple[str, str]:
        """Returns ('done'|'continue'|'fix'|'fail', context)."""
        kind, *paths = arg.split()
        if kind == "rough_cut":
            cut = self.cut_failure(project)
            if cut:
                return "fail", cut
            if len(paths) < 2:
                return "fix", "GATE rough_cut needs <cut transcript> <rough cut video>; yield it again with both."
            tr, media = (self.resolve(project, p) for p in paths[:2])
            out = os.path.join(project, "work", "autopilot", "script_match.json")
            res = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "qa", "script_match.py"),
                                  os.path.join(project, "script.md"), tr, "--media", media, "--json", out],
                                 capture_output=True, text=True)
            line = (res.stdout.strip() or res.stderr.strip()).splitlines()[-1:] or ["no output"]
            self.log(stage, line[0])
            if res.returncode == 2:   # the gate could not run (bad paths): the stage fixes it, twice at most
                ap["gate_errors"] = ap.get("gate_errors", 0) + 1
                if ap["gate_errors"] > 2:
                    return "fail", f"rough-cut gate could not run: {line[0]}"
                return "fix", f"The rough-cut gate could not run: {line[0]}. Yield GATE rough_cut with existing paths."
            ap["gate_errors"] = 0
            if res.returncode == 0:
                m = re.search(r"match (\d\.\d+)", line[0])
                self.approve(project, "rough_cut", f"auto-approved (match {m.group(1) if m else '?'})")
                self.decide(ap, f"{rel(project)} rough_cut=auto-approved: {line[0]}")
                return "done", ""
            self.notify(f"rough cut needs you ({os.path.basename(project)})",
                        f"{line[0]}\nRough cut: {rel(media)}\nReport: {rel(out)}")
            reply = self.wait_reply(None)
            if self.is_ok(reply):
                self.approve(project, "rough_cut", "user reply ok in autopilot")
                self.decide(ap, f"{rel(project)} rough_cut approved by you after: {line[0]}")
                return "done", ""
            return "fix", (f"The user's change note on the rough cut (script match: {line[0]}):\n{reply}\n"
                           "Apply it, re-render the rough cut, and yield GATE rough_cut again.")
        if kind == "motion":
            clips = [rel(self.resolve(project, p)) for p in paths]
            self.notify(f"motion tests ready ({os.path.basename(project)})",
                        "\n".join(clips) + f"\nAuto-approves in {MOTION_WAIT // 60} min without a reply.")
            reply = self.wait_reply(MOTION_WAIT)
            if reply is None or self.is_ok(reply):
                how = "auto-approved (timeout)" if reply is None else "user reply ok in autopilot"
                self.approve(project, "stills", how)
                self.decide(ap, f"{rel(project)} motion={how}")
                return "continue", "The motion tests are approved. Continue the stage: the full render."
            return "fix", (f"The user's change note on the motion tests:\n{reply}\n"
                           "Apply it, re-render the tests, and yield GATE motion again.")
        return "fix", f"Unknown gate '{kind}'. Use GATE rough_cut … or GATE motion …"

    # ---------- the loop ----------

    def next_step(self, ap: dict):
        for project, stage in plan(self.project):
            if stage not in ap["done"]:
                return project, stage
        return None

    def dry_run(self, ap: dict) -> int:
        print(f"Autopilot plan for {rel(self.project)} (dry run, nothing runs):")
        if ap.get("pending"):
            p = ap["pending"]
            print(f"  resume: {p['stage']} · {p['kind']} {p.get('arg', '')}".rstrip())
        for project, stage in plan(self.project):
            model, effort = model_for(stage)
            mark = "done" if stage in ap["done"] else "todo"
            print(f"  [{mark}] {rel(project)} · {LABEL[stage]} · {model}{f' ({effort})' if effort else ''}")
        print(f"  gates: rough cut (script match, waits if it fails) · motion tests ({MOTION_WAIT // 60}-min auto-OK)")
        return 0

    def run(self) -> int:
        ap = self.load()
        if self.dry:
            return self.dry_run(ap)
        os.makedirs(self.dir, exist_ok=True)
        stalls = 0
        while True:
            step = self.next_step(ap)
            if step is None:
                self.summary(ap, "Finished")
                return 0
            project, stage = step
            pend = ap.get("pending") if (ap.get("pending") or {}).get("stage") == stage else None
            if pend and pend["kind"] == "batch":
                ctx = self.batch(ap, project, stage, pend["arg"], False)
                if ctx and ctx.startswith("FAILED_TWICE"):
                    return self.fail(ap, stage, f"batch failed twice: {ctx.split(' ', 1)[1]}")
                pend = {"stage": stage, "kind": "continue", "arg": ctx}
            elif pend and pend["kind"] == "gate":
                result, ctx = self.gate(ap, project, stage, pend["arg"])
                if result == "done":
                    ap["done"].append(stage)
                    ap["pending"] = None
                    self.save(ap)
                    continue
                pend = {"stage": stage, "kind": result, "arg": ctx, "now": result == "fail"}
            if pend and pend["kind"] == "fail" and pend.get("now"):
                return self.fail(ap, stage, pend["arg"])
            if pend and pend["kind"] == "fail":
                pend = {"stage": stage, "kind": "continue",
                        "arg": f"The last run stopped with FAIL: {pend['arg']}. The user has fixed it; re-check and continue."}
            ap["pending"] = pend
            self.save(ap)
            extra = ""
            if pend:
                verb = "Fix run" if pend["kind"] == "fix" else "Continuation"
                extra = f"{verb} of this stage. {pend.get('arg') or ''}"
            for path, rec in ap["batches"].items():   # a background batch this stage may wait on
                if rec.get("rc") is None and rec.get("pid") and self.alive(rec["pid"]):
                    extra += (f"\n\nThe batch {rel(path)} is running in the background: do the work that does not "
                              f"need it first, then yield WAIT_BATCH {rel(path)}.")
            status, arg = self.run_claude(project, stage, self.stage_prompt(project, stage, ap, extra))
            then_next = status == "WAIT_BATCH" and "--then-next" in arg.split()[1:]
            if (status == "STAGE_DONE" or then_next) and stage in SYNC_STAGES:
                if then_next:   # the last stage's renders must exist before they can be measured
                    status, arg = "WAIT_BATCH", arg.split()[0]
                else:
                    bad = self.sync_failures(project)
                    if bad:
                        return self.fail(ap, stage, " | ".join(bad))
            if status == "STAGE_DONE":
                ap["done"].append(stage)
                ap["pending"] = None
                stalls = 0
            elif status == "WAIT_BATCH":
                parts = arg.split()
                if not parts:
                    ap["pending"] = {"stage": stage, "kind": "fix", "arg": "WAIT_BATCH needs a batch file path."}
                elif "--then-next" in parts[1:]:
                    path = self.resolve(project, parts[0])
                    self.batch(ap, project, stage, path, True)
                    self.decide(ap, f"{stage}: {rel(path)} runs in the background beside the next stage")
                    ap["done"].append(stage)
                    ap["pending"] = None
                else:
                    ap["pending"] = {"stage": stage, "kind": "batch", "arg": self.resolve(project, parts[0])}
                stalls = 0
            elif status == "GATE":
                ap["pending"] = {"stage": stage, "kind": "gate", "arg": arg}
                stalls = 0
            elif status == "FAIL":
                return self.fail(ap, stage, arg)
            else:   # CONTINUE (context handoff) or no status line
                stalls += 1
                if stalls >= MAX_CONTINUES:
                    return self.fail(ap, stage, f"{MAX_CONTINUES} runs in a row ended without progress ({arg})")
                ap["pending"] = {"stage": stage, "kind": "continue",
                                 "arg": "The previous run handed off mid-stage; pick up from its handoff."}
            self.save(ap)

    def fail(self, ap: dict, stage: str, reason: str) -> int:
        ap["pending"] = {"stage": stage, "kind": "fail", "arg": reason}
        ap["gate_errors"] = 0
        self.save(ap)
        self.notify(f"stopped at {stage}", f"FAIL {reason}\nFix it, then run the same command again.")
        self.summary(ap, f"Stopped at {stage}: {reason}")
        return 1


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--prompt", help="the editing prompt (default: <project>/editing-prompt.md)")
    ap.add_argument("--dry-run", action="store_true", help="print the planned steps; run nothing")
    args = ap.parse_args(argv)
    project = os.path.normpath(args.project if os.path.isabs(args.project) else os.path.join(os.getcwd(), args.project))
    project = os.path.relpath(project, ROOT) if project.startswith(ROOT + os.sep) else project
    os.chdir(ROOT)
    if not os.path.isdir(project):
        sys.exit(f"autopilot: {project} not found (create it with /new-video)")
    prompt = args.prompt or os.path.join(project, "editing-prompt.md")
    if not args.dry_run:
        if not os.environ.get("AUTOPILOT_INHIBITED") and shutil.which("systemd-inhibit"):
            env = dict(os.environ, AUTOPILOT_INHIBITED="1")
            os.execvpe("systemd-inhibit", ["systemd-inhibit", "--what=sleep:idle", "--who=video-toolkit autopilot",
                                           "--why=a video edit is running", sys.executable, os.path.abspath(__file__),
                                           *argv], env)
        if not os.environ.get("TMUX"):
            print("Tip: run autopilot inside tmux (tmux new -s edit), so closing the terminal doesn't stop it.")
    return Pilot(project, prompt if os.path.isfile(prompt) else None, args.dry_run).run()


if __name__ == "__main__":
    sys.exit(main())
