#!/usr/bin/env python3
"""Autopilot: run a whole edit, stage by stage, with fresh headless Claude sessions (pipeline/autopilot.md).

usage: tools/autopilot.py projects/<name> [--prompt projects/<name>/editing-prompt.md] [--dry-run]
       tools/autopilot.py projects/<name> --providers claude|codex|both [--start claude|codex]
       tools/autopilot.py projects/<name> --status [--watch]   (from another tab while it runs)

Plain code, no model of its own: it reads project-state.json, runs the next stage with
`claude -p … --output-format stream-json --verbose`, prints one line per tool call (and per batch job start/end),
reads the stage's status line from the stream's result event, runs batches and gates itself,
and never waits on the user for more than 3 minutes: an unanswered gate auto-approves and an unanswered failure is
waived. The one exception is the storyboard gate, which waits for the reply. Only the user stops it. A failure first gets up to 2 Sonnet repair runs
(pipeline/autopilot.md → Repair). Re-running it resumes; nothing finished repeats.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import select
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools import autopilot_ui as ui  # noqa: E402
from tools import project_state as pst  # noqa: E402
from tools import offline_work as off  # noqa: E402
import usage_limit as ul  # noqa: E402
from tools import codex_runner as cr  # noqa: E402
from tools import limit_flag as lf  # noqa: E402
from tools import limit_log as llog  # noqa: E402
from tools import providers as pv  # noqa: E402
from tools.project_log_lock import project_log_lock  # noqa: E402

EN_STAGES = ("prep", "cut", "compose", "deliver")
TWIN_STAGES = ("hindi-h1", "hindi-h2")
LABEL = {"prep": "1 · Prep", "cut": "2 · Cut", "compose": "3 · Compose", "deliver": "4 · Deliver",
         "hindi-h1": "H1 · Prep + Cut (pipeline/hindi-twin.md)",
         "hindi-h2": "H2 · Map, render, deliver (pipeline/hindi-twin.md)"}
STATE_STAGE = {"hindi-h1": "cut", "hindi-h2": "deliver"}   # project-state.json stage of each twin stage
SHORT = {"prep": "Prep", "cut": "Cut", "compose": "Compose", "deliver": "Deliver", "hindi-h1": "H1", "hindi-h2": "H2"}
NAME = {**SHORT, "hindi-h1": "Hindi H1 · Prep + Cut", "hindi-h2": "Hindi H2 · map, render, deliver"}
ACTION = re.compile(r"^\d\d:\d\d [│·] ")   # a progress line in log.txt (banners excluded)
JOB_LANE = re.compile(r"^(gpu|enc|cpu|net)(,\S*)?$")
HEARTBEAT = 60             # seconds of silence before a "still running" line
REPAIR_MAX = 2             # repair runs per failure point (same stage and step)
REPAIR = re.compile(r"\b(REPAIRED|GIVE_UP)\b[ \t:]*(.*)$")
# A gate or driver refusal is structural: a repair run cannot fix it and a waiver only hides it (case
# data-05-reranking-filtering-22-hi, 2026-12-22: the Hindi twin ran before English was final; its runs were repaired,
# then waived after 3 minutes). Stop the run with the gate's own words instead.
STRUCTURAL = re.compile(r"twin gate refused|gate\.py\b.*refus|driver change|outside (?:the |its )?(?:permitted )?scope", re.I)
H1_STAGES = ("prep", "cut", "hindi-h1")


def is_twin(project: str) -> bool:
    """A Hindi twin reuses the English storyboard and motion tests: it never stops for them."""
    from tools.twin import common
    return bool(common.read_state(project).get("twin_of"))


def twin_problems(project: str, stage: str) -> list[str]:
    """What tools/twin/gate.py refuses for a Hindi twin project before `stage` (H1 stages skip the final approval).
    A project that is not a twin has no preflight."""
    from tools.twin import common, gate
    if not common.read_state(project).get("twin_of"):
        return []
    return gate.problems(project, h1=stage in H1_STAGES)


NO_REPAIR = re.compile(r"voice[- ]?(?:clean\w*|gate)|cleaning gate|listening gate|re-?record", re.I)
GLOBAL_DIRS = ("tools/", "components/", "pipeline/", "templates/", "config/", ".claude/skills/", ".claude/agents/")
FORBIDDEN = re.compile(r"(^|/)raw/|^tools/autopilot\.py$|^tools/usage_\w+\.py$|^\.claude/settings[^/]*\.json$|^tools/hooks/|^\.claude/hooks/"
                       r"|^tools/autopilot_ui\.py$|^tools/qa/[^/]*\.json$|^CLAUDE\.md$|^brand\.md$|^brands/|^projects/[^/]+/script\.md$")
TEST_CMD = re.compile(r"unittest|pytest|\btests/|test_\w+\.py")
TOOLS = os.path.dirname(os.path.abspath(__file__))
SYNC_STAGES = ("deliver", "hindi-h2")
STATUS = re.compile(r"^\W*(STAGE_DONE|WAIT_BATCH|GATE|CONTINUE|FAIL)\b[ \t:]*(.*)$", re.M)
INLINE = re.compile(r"\b(STAGE_DONE|WAIT_BATCH|GATE|CONTINUE|FAIL)\b[ \t:]*(.*)$")
# "You've hit your 5-hour limit · resets 1:50am", "hit your weekly limit", "hit your usage limit", …
LIMIT = re.compile(r"usage limit|rate limit|limit reached|hit your (?:[\w-]+ )?limit|\b429\b|overloaded", re.I)
GPU_ERROR = re.compile(r"out of memory|OutOfMemory|CUDA (?:error|driver)|no CUDA|CUBLAS_STATUS|cudnn|GPU busy", re.I)
GPU_RETRY_WAIT = 60        # seconds a GPU-failed batch waits for free VRAM before the driver's one re-run
GATE_WAIT = 180            # seconds any gate waits for a reply before it auto-approves
LIMIT_RETRY = 1800         # usage limit with no reset time: retry every 30 min
MAX_CONTINUES = 3          # CONTINUE runs in a row that changed no work file before it fails
WAIVE_MAX = 2              # waived re-runs of a stage; the next failure skips it
VOICE_RETRY = ("The user did not answer. Retry once before anything is waived: find why the voice gate failed and fix "
               "it however you can, clean the recording again and re-run the gate's report checks. Never edit raw/, a "
               "report or a threshold. If it still fails, end with FAIL voice-gate <reason>.")
WAIVED = ("It was waived: the user did not answer, so what failed counts as passed. Do not stop on it again: go on and "
          "complete everything the editing prompt asks. Leave out only what cannot be produced at all, and list every "
          "waived or missing item in work/autopilot/flags.md as '- ! …'. Report check results as they are: never edit "
          "a report, a threshold or a test to make something look passed.")
CONTRACT = ("End your last message with exactly one status line: STAGE_DONE · WAIT_BATCH <batch file> [--then-next] · "
            "GATE rough_cut <cut transcript> <rough cut video> · GATE storyboard <work/storyboard.md> · "
            "GATE motion <clip> <clip> <clip> · CONTINUE · "
            "FAIL <reason>. A voice-cleaning gate failure on the recording itself: FAIL voice-gate <reason>.")


# a batch file that renders pictures of the composition: not allowed before the storyboard approval
RENDERS = re.compile(r"render_chain|renderStill|renderMedia|remotion\b[^\n]*\b(?:render|still)\b|motion_(?:test|strip)")
EARLY_MAX = 2              # early Compose yields turned into a fix run before autopilot stops


# ---------- small helpers ----------

def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def rel(path: str) -> str:
    return os.path.relpath(path, ROOT)


def hhmm(t: float | None = None) -> str:
    return datetime.fromtimestamp(time.time() if t is None else t).strftime("%H:%M")


def one_line(text, n: int = 80) -> str:
    return " ".join(str(text).split())[:n]


def tool_line(name: str, inp) -> str:
    """`Bash: render beat stills`: the call's description, else the first 80 chars of its command, file or query."""
    inp = inp if isinstance(inp, dict) else {}
    text = inp.get("description")
    if not text:
        for key in ("command", "file_path", "notebook_path", "path", "pattern", "url", "query", "skill", "prompt"):
            if inp.get(key):
                text = inp[key]
                if key.endswith("path") and isinstance(text, str) and text.startswith(ROOT + os.sep):
                    text = rel(text)
                break
    return f"{name}: {one_line(text)}" if text else name


def batch_jobs(path: str) -> list[tuple[str, str]]:
    """(job id, lane) for every job line of a batch file; 'serial' when it has no lane field."""
    jobs = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                fields = [x.strip() for x in line.split("|")]
                lane = fields[3] if len(fields) >= 5 and JOB_LANE.match(fields[3]) else "serial"
                jobs.append((fields[0], lane.split(",")[0]))
    except OSError:
        pass
    return jobs


def job_status(jobs_dir: str, jid: str, since: float) -> dict | None:
    """None: not started in this batch run · {'state': 'running'} · the finished job's .status fields."""
    status, log = os.path.join(jobs_dir, f"{jid}.status"), os.path.join(jobs_dir, f"{jid}.log")
    try:
        if os.path.getmtime(status) >= since - 1:
            out = {}
            with open(status, encoding="utf-8") as f:
                for line in f:
                    if line.startswith("log_tail<<"):
                        break
                    key, _, val = line.strip().partition("=")
                    out[key] = val
            return out
    except OSError:
        pass
    try:
        if os.path.getmtime(log) >= since - 1:
            return {"state": "running"}
    except OSError:
        pass
    return None


def gpu_line() -> str:
    if not shutil.which("nvidia-smi"):
        return "GPU: nvidia-smi not found"
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10).stdout
        name, util, used, total, temp = [x.strip() for x in out.splitlines()[0].split(",")]
        return f"GPU: {name} · {util}% · {int(used) / 1024:.1f}/{int(total) / 1024:.1f} GB · {temp}°C"
    except (subprocess.SubprocessError, ValueError, IndexError, OSError):
        return "GPU: nvidia-smi gave no reading"


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def git_dirty() -> dict[str, str]:
    """Toolkit files git sees as changed: path -> content hash ('' for a deleted path)."""
    out = {}
    for entry in git("status", "--porcelain=v1", "-z").stdout.split("\0"):
        path = entry[3:]
        if not path or entry[:1] == "R":
            continue
        full = os.path.join(ROOT, path)
        sha = ""
        if os.path.isfile(full) and os.path.getsize(full) < 50_000_000:
            with open(full, "rb") as f:
                sha = hashlib.sha256(f.read()).hexdigest()
        out[path] = sha or ("dir" if os.path.isdir(full) else "")
    return out


def section(path: str, heading: str, limit: int = 6000) -> str:
    """The text of the last `heading` section of a markdown file (up to the next heading of that level or higher)."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return ""
    i = text.rfind(heading)
    if i < 0:
        return ""
    level = heading.split(" ")[0]
    stop = re.compile(r"^#{1,%d} " % len(level), re.M)
    m = stop.search(text, i + len(heading))
    return text[i:m.start() if m else len(text)].strip()[:limit]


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


def sonnet(provider: str = "claude") -> str:
    """The repair model: Sonnet only, never Opus (on Codex: its production tier, never the creative one)."""
    if provider == "codex":
        return pv.model("codex", "production", ROOT)[0]
    models = routing().get("models", {})
    ids = [m.get("id", "") for tier, m in sorted(models.items(), key=lambda kv: kv[0] != "production")]
    return next((i for i in ids if "sonnet" in i), "sonnet")


def model_for(stage: str, provider: str = "claude") -> tuple[str, str | None]:
    cfg = routing()
    tier = cfg.get("autopilot", {}).get("stages", {}).get(stage, "production")
    if provider == "codex":
        return pv.model("codex", tier, ROOT)
    model = cfg["models"][tier]
    return model["id"], model.get("default_effort")


def storyboard_config() -> dict:
    """config/autopilot.json -> storyboard_gate. timeout_s None: wait for the reply forever."""
    try:
        with open(os.path.join(ROOT, "config", "autopilot.json"), encoding="utf-8") as f:
            cfg = json.load(f).get("storyboard_gate") or {}
    except (OSError, ValueError):
        cfg = {}
    return {"timeout_s": cfg.get("timeout_s"), "renotify_s": cfg.get("renotify_s") or 1800}


def review_section(path: str) -> str:
    """The `## Review` section of a storyboard, '' when it has none."""
    with open(path, encoding="utf-8") as f:
        m = re.search(r"^## Review\b.*?(?=^## |\Z)", f.read(), re.M | re.S)
    return m.group(0).strip() if m else ""


def resume_config() -> dict:
    """config/context.json -> autopilot: the resume thresholds (no defaults in code beyond 'never resume')."""
    try:
        with open(os.path.join(ROOT, "config", "context.json"), encoding="utf-8") as f:
            cfg = json.load(f).get("autopilot") or {}
    except (OSError, ValueError):
        cfg = {}
    return {k: cfg.get(k, 0) for k in ("resume_max_gap_s", "resume_max_ctx_tokens", "resume_cold_ctx_tokens")}


MODES = ("claude", "codex", "both")
CHOICES = {"": ("both", "claude"), "1": ("both", "claude"), "2": ("both", "codex"), "3": ("claude", None),
           "4": ("codex", None)}
SINGLE_NOTE = {
    "claude": ("Claude-only run: never call Codex (no `codex` command, no `tools/codex_subagent.py`, no usage check "
               "of it). The boilerplate chain is Copilot → cursor-agent → Haiku subagent."),
    "codex": ("Codex-only run: never call Claude (no `claude` command). The boilerplate chain is Copilot → "
              "cursor-agent → `tools/codex_subagent.py worker`.")}


def saved_run(project: str) -> dict:
    return pst.load_state(project).get("autopilot") or {}


def mode_line(mode: str | None, provider: str | None) -> str:
    if not mode:
        return "Providers: not chosen yet (default: both, starting on claude)"
    return f"Providers: {'both (failover)' if mode == 'both' else mode + ' only'} · current: {provider}"


def ask_providers(read=input) -> tuple[str, str | None]:
    """Asked once, at launch, when no flag was given and the run has no saved mode."""
    print("Providers for this run?\n  1) both, starting on Claude (default)\n  2) both, starting on Codex\n"
          "  3) Claude only\n  4) Codex only")
    while True:
        try:
            reply = read("Choose 1-4 [1]: ").strip()
        except EOFError:
            reply = ""
        if reply in CHOICES:
            return CHOICES[reply]


class Pilot:
    def __init__(self, project: str, prompt: str | None, dry: bool, providers: str | None = None,
                 start: str | None = None):
        self.project = os.path.normpath(project)
        self.prompt_file = prompt
        self.dry = dry
        self.dir = os.path.join(self.project, "work", "autopilot")
        self.bg: dict[str, subprocess.Popen] = {}
        # live progress (printed, appended to log.txt, mirrored in live.json for --status)
        self.lock = threading.RLock()
        self.stage: str | None = None
        self.stage_t0 = time.time()
        self.last = ""
        self.last_print = time.time()
        self.waiting: str | None = None
        self.watch: dict[str, dict] = {}   # batch file -> jobs being reported
        self.tag = ""                        # prefix of tool lines ("🔧 " during a repair run)
        self.calls: list[str] = []           # tool lines of the current claude run
        self.usage: dict = {}                # usage of the last claude run
        self.repairs: dict[str, int] = {}    # failure point -> repair runs this driver run
        self.ui = ui.Console()
        self.steps: dict[str, int] = {}      # stage -> number of its last tool call
        self.batch_no: dict[str, int] = {}   # batch file -> its number in this run
        self.deadline: float | None = None   # when the current wait ends
        self.applying: dict | None = None    # your comment being worked on: {n, stage, project, text, since}
        self.result = ""                     # last message of the last claude run
        self.windows: dict = {}              # 5-hour / weekly utilization from the stream's rate_limit_event
        self.ulcfg = ul.config(ROOT)
        self.rcfg = resume_config()
        self.run_info: dict = {}             # last claude run: session_id, ctx (last turn's context), first_turn tokens
        # account-wide: current provider, blocked-until per provider (a dry run never touches the real one)
        self.pstate = pv.load_state(ROOT) if not dry else pv.load_state(os.path.join(ROOT, "nonexistent"))
        saved = saved_run(self.project)
        self.mode = providers or saved.get("providers") or "both"
        self.chosen = bool(providers or saved.get("providers"))
        if self.mode != "both":
            self.provider = self.mode
        elif start or providers:   # a new flag: claude unless --start says otherwise
            self.provider = start or "claude"
        else:
            self.provider = saved.get("provider") or self.pstate["current"]
        self.pstate["current"] = self.provider
        self.flagged: dict | None = None     # the threshold crossed during the current run (limit flag raised)
        self.extra_repairs: list[dict] = []  # safety-stop re-runs, moved into ap["repairs"] by record_run
        self.ap: dict | None = None          # the run's saved state, for work done while waiting
        self.offline_notes: list[str] = []   # what was done at a usage limit, told to the next run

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
        ap["providers"], ap["provider"] = self.mode, self.provider   # a restart without a flag keeps them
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

    # ---------- live progress ----------

    def append_log(self, line: str) -> None:
        if not self.dry:
            os.makedirs(self.dir, exist_ok=True)
            with open(os.path.join(self.dir, "log.txt"), "a", encoding="utf-8") as f:
                f.write(line + "\n")

    def where(self, stage: str) -> str:
        """`2/6 Cut`: the stage's number in this run's plan."""
        order = [s for _, s in plan(self.project)]
        name = SHORT.get(stage, stage)
        return f"{order.index(stage) + 1}/{len(order)} {name}" if stage in order else name

    def say(self, stage: str, text: str, style: str | None = None) -> None:
        """One progress line: `21:34 │ 2/6 Cut     │ #012 Bash: render beat stills`."""
        with self.lock:
            if self.applying and self.applying["stage"] == stage:
                text = f"🛠{self.applying['n']} {text}"
            line = f"{hhmm()} │ {self.where(stage):<11} │ {text}"
            self.ui.line(line, style)
            self.append_log(line)
            self.last, self.last_print = text, time.time()

    def step(self, stage: str, text: str) -> None:
        """A numbered tool call of a stage (numbers run on across its runs and resumes)."""
        self.steps[stage] = n = self.steps.get(stage, 0) + 1
        self.say(stage, f"#{n:03d} {text}", "retry" if self.tag else "action")

    def banner(self, text: str, style: str = "stage") -> None:
        with self.lock:
            line = f"══ {text} " + "═" * max(3, 76 - len(text))
            self.ui.line("\n" + line, style)
            self.append_log(line)
            self.last_print = time.time()

    def write_live(self) -> None:
        """work/autopilot/live.json: what --status reads from another tab."""
        if self.dry:
            return
        with self.lock:
            data = {"pid": os.getpid(), "stage": self.stage, "label": LABEL.get(self.stage or "", ""),
                    "stage_started": self.stage_t0, "waiting": self.waiting, "updated": time.time(),
                    "where": self.where(self.stage) if self.stage else "", "deadline": self.deadline,
                    "provider": self.provider,
                    "batches": {p: {"since": w["since"], "stage": w["stage"], "started": w["t_start"]}
                                for p, w in self.watch.items()}}
            os.makedirs(self.dir, exist_ok=True)
            tmp = os.path.join(self.dir, "live.json.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1)
            os.replace(tmp, os.path.join(self.dir, "live.json"))

    def set_waiting(self, what: str | None) -> None:
        with self.lock:
            self.waiting = what
            if not what:
                self.deadline = None
            self.last_print = time.time()
            self.write_live()

    def enter_stage(self, ap: dict, stage: str) -> None:
        if self.stage == stage:
            return
        started = ap.setdefault("stage_started", {})
        self.steps.setdefault(stage, ap.get("steps", {}).get(stage, 0))
        name = f"STAGE {self.where(stage).split()[0]} · {NAME[stage]}"
        with self.lock:
            if stage in started:
                self.stage_t0 = started[stage]
                self.banner(f"{name} · resumed {hhmm()} (started {hhmm(self.stage_t0)})")
            else:
                self.stage_t0 = started[stage] = time.time()
                self.save(ap)
                self.banner(f"{name} · started {hhmm(self.stage_t0)}")
            self.stage = stage
            self.write_live()

    def mark_stage(self, project: str, stage: str) -> None:
        """Set the stage in the project's project-state.json before each stage run: the log hook reads it when the
        prompt is submitted and books the run's tokens to it."""
        want = STATE_STAGE.get(stage, stage)
        if self.dry:
            return
        with project_log_lock(project):
            st, err = pst.try_load_state(project)
            if err or st is None or (st.get("stage"), st.get("status")) == (want, "in_progress"):
                return
            st["stage"], st["status"] = want, "in_progress"
            pst.save_state(project, st)

    def stage_done(self, ap: dict, stage: str) -> None:
        ap["done"].append(stage)
        t0 = ap.get("stage_started", {}).get(stage, self.stage_t0)
        ap.setdefault("steps", {})[stage] = self.steps.get(stage, 0)
        state = "SKIPPED (not completed)" if stage in ap.get("skipped", []) else "done"
        self.banner(f"STAGE {self.where(stage).split()[0]} · {NAME[stage]} · {state} in {ui.dur(time.time() - t0)}",
                    "fail" if state != "done" else "ok")
        with self.lock:
            self.stage = None
            self.write_live()

    def watch_batch(self, stage: str, path: str, since: float, pid: int | None) -> None:
        with self.lock:
            self.watch[path] = {"stage": stage, "since": since, "pid": pid, "jobs": batch_jobs(path),
                                "t_start": {}, "ended": set()}
            self.write_live()

    def scan_batch(self, path: str) -> bool:
        """Print each job start and end once. True when every job has ended."""
        w = self.watch.get(path)
        if not w:
            return True
        jobs_dir, changed = os.path.dirname(path), False
        batch = f"batch {self.batch_no.get(path, '?')}"
        for number, (jid, lane) in enumerate(w["jobs"], 1):
            job = f"{batch} · job {number}/{len(w['jobs'])} {jid}"
            if jid in w["ended"]:
                continue
            st = job_status(jobs_dir, jid, w["since"])
            if st is None:
                continue
            state = st.get("state", "?")
            if jid not in w["t_start"] and state != "skipped":
                w["t_start"][jid] = time.time()
                self.say(w["stage"], f"▷ {job} started · {lane}", "job")
                changed = True
            if state != "running":
                w["ended"].add(jid)
                w["t_start"].pop(jid, None)
                secs = f" · {st['seconds']} s" if st.get("seconds") else ""
                mark, style = {"failed": ("✖", "fail"), "skipped": ("↷", "quiet")}.get(state, ("✔", "job"))
                self.say(w["stage"], f"{mark} {job} {state} · {st.get('lane', lane)}{secs}", style)
                changed = True
        if changed:
            self.write_live()
        return len(w["ended"]) == len(w["jobs"])

    def unwatch(self, path: str) -> None:
        with self.lock:
            self.scan_batch(path)
            self.watch.pop(path, None)
            self.write_live()

    def ticker(self) -> None:
        """Background thread: batch job lines and the 60-s heartbeat."""
        while True:
            time.sleep(2)
            with self.lock:
                for path in list(self.watch):
                    w = self.watch[path]
                    if self.scan_batch(path) or (w["pid"] and not self.alive(w["pid"])):
                        self.unwatch(path)
                if self.stage and not self.waiting and time.time() - self.last_print >= HEARTBEAT:
                    mins = int((time.time() - self.stage_t0) // 60)
                    self.ui.line(f"{hhmm()} │ {self.where(self.stage):<11} │ … still running · {mins} min · "
                                 f"last: {one_line(self.last or 'none', 90)}", "quiet")
                    self.last_print = time.time()

    # ---------- output ----------

    def log(self, stage: str, status: str, seconds: float = 0, usage: dict | None = None, cost=None) -> None:
        if re.match(r"(STAGE_DONE|REPAIRED)\b|.*\bexit 0$|.*already done", status):
            mark, style = "✔", "ok"
        elif re.match(r"(FAIL|GIVE_UP)\b|claude exited|.*\bexit [1-9]", status):
            mark, style = "✖", "fail"
        elif status.startswith("usage limit"):
            mark, style = "⏸", "retry"
        elif status.startswith("batch "):
            mark, style = "▣", "batch"
        else:
            mark, style = "●", "run"
        facts = [ui.dur(seconds)] if seconds else []
        if usage:
            facts.append(f"tokens in={usage.get('input_tokens', 0):,} out={usage.get('output_tokens', 0):,} "
                         f"cache_w={usage.get('cache_creation_input_tokens', 0):,} "
                         f"cache_r={usage.get('cache_read_input_tokens', 0):,}")
        if isinstance(cost, (int, float)):
            facts.append(f"${cost:.2f}")
        self.say(stage, f"{mark} {one_line(status, 160)}" + (f"  ({' · '.join(facts)})" if facts else ""), style)

    def notify(self, title: str, body: str) -> None:
        with self.lock:
            self.ui.line(f"\a\n╭─ 🔔 {title} " + "─" * max(3, 70 - len(title)), "ask")
            for line in body.splitlines():
                self.ui.line(f"│ {line}")
            self.ui.line("╰" + "─" * 75, "ask")
        self.append_log(f"{hhmm()} 🔔 {title}: {one_line(body, 400)}")
        if shutil.which("notify-send"):
            subprocess.run(["notify-send", "-u", "critical", f"Autopilot: {title}", body[:400]],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    def options(self, ok: str, comment: str, silence: str, stop: str = "stop autopilot",
                wait: float | None = GATE_WAIT) -> str:
        """The choices shown in every question. `wait` None: no timer, nothing happens on silence."""
        limit = f"no reply in {ui.clock(wait)}" if wait is not None else "no reply"
        tail = " Every key restarts the countdown." if wait is not None else ""
        return (f"\nType a number, then Enter (here, or write it to {rel(self.reply_file())}):\n"
                f"  1    → OK: {ok}\n"
                f"  2    → comment what to change: press 2, Enter (the timer stops), then type or paste your comment, "
                f"then Enter → {comment}\n"
                f"  stop → {stop}\n"
                f"  {limit} → {silence}\n"
                f"Enter sends; end a line with \\ for another line.{tail}")

    def heard(self, ap: dict, project: str, stage: str, about: str, reply: str | None, then: str,
              fix: bool = False) -> None:
        """Show and keep the user's comment, word for word, and say what happens because of it."""
        with self.lock:
            if reply is None:
                self.say(stage, f"⌛ no reply to {about} → {then}", "retry")
                return
            number = len(ap.setdefault("comments", [])) + 1
            ap["comments"].append({"n": number, "time": now()[:16], "where": self.where(stage), "about": about,
                                   "project": rel(project), "text": reply, "then": then})
            first, *more = reply.splitlines() or [""]
            self.say(stage, f"💬 comment {number} on {about}: “{first}”", "reply")
            for line in more:
                self.say(stage, f"   {line}", "reply")
            self.say(stage, f"↳ {then}", "reply")
            if fix:
                self.applying = ap["applying"] = {"n": number, "stage": stage, "project": project,
                                                  "text": reply, "since": time.time()}
                self.say(stage, "implementing it now; every step below is marked with your comment number", "reply")
        self.save(ap)

    def narrate(self, stage: str, text: str) -> None:
        """What the run working on your comment says it is doing: already in the stream, so 0 extra tokens.
        Screen only: log.txt stays short, a repair run reads its tail."""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        with self.lock:
            for line in lines[:4]:
                self.ui.line(f"{hhmm()} │ {self.where(stage):<11} │ 🛠{self.applying['n']} 💭 {one_line(line, 200)}",
                             "quiet")
            self.last_print = time.time()

    def comment_report(self, ap: dict, outcome: str) -> None:
        """Close the comment being worked on: what changed on disk and what the run reported. Kept in comments.md."""
        note, self.applying = self.applying, None
        ap.pop("applying", None)
        if not note:
            return
        files = sorted(self.changed_files(note["project"], note["since"]))
        report = [line.rstrip() for line in self.result.splitlines()
                  if line.strip() and not STATUS.match(line.replace("`", ""))][:12]
        shown = files[:15] + ([f"… and {len(files) - 15} more"] if len(files) > 15 else [])
        body = [f"Your comment: {one_line(note['text'], 300)}", f"Outcome: {outcome}",
                f"Files changed ({len(files)}):" if files else "Files changed: NONE (nothing in the project moved)",
                *(f"  {f}" for f in shown),
                "The run's own report (not checked by the driver):", *(f"  {line}" for line in report or ["none"])]
        self.say(note["stage"], f"comment {note['n']} · {outcome} · {len(files)} file(s) changed",
                 "ok" if files else "fail")
        with self.lock:
            self.ui.line(f"╭─ 🛠 COMMENT {note['n']} · what was done " + "─" * 40, "reply")
            for line in body:
                self.ui.line(f"│ {line}")
            self.ui.line("╰" + "─" * 75, "reply")
        os.makedirs(self.dir, exist_ok=True)
        with open(os.path.join(self.dir, "comments.md"), "a", encoding="utf-8") as f:
            f.write(f"## Comment {note['n']} · {self.where(note['stage'])} · {now()[:16]}\n\n" + "\n".join(body) + "\n\n")
        self.save(ap)

    def decide(self, ap: dict, text: str) -> None:
        ap["decisions"].append(f"{now()[:16]} {text}")
        self.save(ap)

    @staticmethod
    def runs_table(ap: dict) -> list[str]:
        """## Runs: per stage, the run kinds, first-turn (setup) tokens, total tokens, $ and Read calls on
        pipeline/autopilot.md by stage runs (0 since stage runs use pipeline/autopilot-stage.md)."""
        kinds = ("fresh", "resumed", "continue", "repair", "fix", "retry")
        rows = ap.get("run_stats") or []
        if not rows:
            return []
        out = ["## Runs", "", "| stage | " + " | ".join(kinds) + " | setup tokens | total tokens | $ | reads of autopilot.md |",
               "|---|" + "---|" * (len(kinds) + 4)]
        stages = list(dict.fromkeys(r["stage"] for r in rows))

        def line(name, rs):
            n = [sum(1 for r in rs if r["kind"] == k) for k in kinds]
            reads = sum(r.get("reads", 0) for r in rs if r["kind"] != "repair")   # stage runs only
            return (f"| {name} | " + " | ".join(map(str, n)) + f" | {sum(r['first'] for r in rs):,} | "
                    f"{sum(r['tokens'] for r in rs):,} | ${sum(r['cost'] for r in rs):.2f} | {reads} |")
        out += [line(NAME.get(st, st), [r for r in rows if r["stage"] == st]) for st in stages]
        out += [line("**all**", rows), ""]
        return out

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
                        m = re.search(rf"\b{key}=(\d[\d,]*)", line)
                        tokens[key] += int(m.group(1).replace(",", "")) if m else 0
        if ap.get("waived"):
            ending += " · with waived failures (see the `!` lines)"
        out = [f"# Autopilot summary: {os.path.basename(self.project)}", "", f"**{ending}** ({now()})", "",
               mode_line(self.mode, self.provider), ""]
        out += self.runs_table(ap)
        if ap.get("skipped"):
            out += [f"**Skipped, not completed:** {', '.join(ap['skipped'])}", ""]
        if ap.get("repairs") or ap.get("autofix"):
            out += ["## Repairs"]
            for r in ap.get("repairs", []):
                out += [f"- {r['time']} · {r['stage']} · {r['step']} ({r['n']}/{REPAIR_MAX}) · "
                        f"**{'repaired' if r['ok'] else 'gave up'}**",
                        f"  - failed: {one_line(r['failed'], 300)}",
                        f"  - {'cause → fix' if r['ok'] else 'why'}: {r['line'] or 'none'}",
                        f"  - scope: {r['scope']} · files: {', '.join(r['files']) or 'none'}",
                        f"  - tests: {'; '.join(r['tests']) or 'none'} · tokens in {r['tokens']['in']} / "
                        f"out {r['tokens']['out']}"]
            fix = ap.get("autofix")
            if fix:
                out += [f"- Global fixes: {fix.get('pr') or fix.get('note')} ({', '.join(fix.get('files', []))})"]
            out += [""]
        if top:
            out += ["## Flagged beats (look first)", *top, ""]
        if ap.get("comments"):
            out += ["## Your comments"]
            for c in ap["comments"]:
                text = c["text"].replace("\n", " ⏎ ")
                out += [f"{c['n']}. {c['time']} · {c['where']} · {c['about']}: “{text}” → {c['then']}"]
            out += [""]
        numbered = [f"{n}. {d}" for n, d in enumerate(ap["decisions"], 1)] or ["- none"]
        out += ["## Auto-decisions", *numbered, ""]
        out += ["## Flags from the stages", *(rest or ["- none"]), ""]
        out += [f"Stages done: {', '.join(ap['done']) or 'none'} · tokens in {tokens['in']} / out {tokens['out']}"
                f" · step log: `{rel(logf)}`"]
        text = "\n".join(out) + "\n"
        if not self.dry:
            os.makedirs(self.dir, exist_ok=True)
            with open(os.path.join(self.dir, "summary.md"), "w", encoding="utf-8") as f:
                f.write(text)
        self.ui.line("")
        for line in out:
            style = "stage" if line.startswith("#") else "fail" if line.startswith(("- !", "**Skipped")) else None
            self.ui.line(line, style)

    # ---------- Claude runs ----------

    def stage_prompt(self, project: str, stage: str, ap: dict, extra: str = "", resumed: bool = False) -> str:
        if resumed:   # the session already holds the stage contract and the handoff: only the news and the status line
            return f"{extra}\n\nContinue this stage from where you yielded. {CONTRACT}"
        if stage in TWIN_STAGES:
            head = (f"Autopilot run of the Hindi twin {rel(project)} (English: {rel(self.project)}), session "
                    f"{LABEL[stage]}.")
        else:
            head = f"Autopilot run of Stage {LABEL[stage]} for {rel(project)}."
        text = (f"{head} Follow `pipeline/stages.md` and `pipeline/autopilot-stage.md`; start from the latest "
                f"`### Handoff` in its log.md. Nobody is watching: never ask; decide, log and flag. {CONTRACT}")
        first = plan(self.project)[0][1]
        if stage == first and not ap["done"] and self.prompt_file and os.path.isfile(self.prompt_file):
            with open(self.prompt_file, encoding="utf-8") as f:
                text += f"\n\nThe editing prompt ({rel(self.prompt_file)}):\n\n{f.read()}"
        if extra:
            text += f"\n\n{extra}"
        return text

    def record_run(self, ap: dict, stage: str, kind: str) -> None:
        """One row for the Runs table (summary.md): kind, first-turn (setup) tokens, total tokens, $, driver-doc reads."""
        u = self.run_info.get("usage") or {}
        total = sum(int(u.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                                  "cache_read_input_tokens"))
        cost = self.run_info.get("cost")
        reruns = os.path.join(self.dir, "safety-reruns.jsonl")   # tools/codex_subagent.py's fallbacks
        with contextlib.suppress(OSError, ValueError):
            with open(reruns, encoding="utf-8") as f:
                for line in f:
                    r = json.loads(line)
                    self.extra_repairs.append({"time": r["time"], "stage": stage, "step": f"{r['agent']} safety stop?",
                                               "n": 1, "ok": True, "failed": r.get("why", ""), "scope": "video",
                                               "line": f"{r['model']} ended without a report; re-ran once on {r['fallback']}",
                                               "files": [], "tests": [], "tokens": {}})
            os.remove(reruns)
        if self.extra_repairs:   # safety-stop re-runs (run_claude) are listed under Repairs
            ap.setdefault("repairs", []).extend(self.extra_repairs)
            self.extra_repairs = []
        ap.setdefault("run_stats", []).append({
            "stage": stage, "kind": kind, "first": self.run_info.get("first_turn") or 0, "tokens": total,
            "cost": cost if isinstance(cost, (int, float)) else 0, "reads": self.run_info.get("reads", 0)})

    def resume_id(self, ap: dict, stage: str, pend: dict | None, at: float | None = None) -> str | None:
        """The session to resume for a batch continuation, else None (a fresh run).
        Resume if (gap since the yield <= resume_max_gap_s AND context < resume_max_ctx_tokens) OR
        context < resume_cold_ctx_tokens at any gap. Only for a continuation after a WAIT_BATCH of this stage;
        a repair run, a stage change, a CONTINUE or a fix run clears or skips it (see run loop, repair())."""
        sess = ap.get("session")
        if not sess or not pend or pend.get("kind") != "continue" or not pend.get("resume_ok"):
            return None
        if sess.get("stage") != stage or not sess.get("id"):
            return None
        gap = (at if at is not None else time.time()) - sess.get("ended_at", 0)
        ctx, c = sess.get("ctx", 1 << 60), self.rcfg
        if ctx < c["resume_cold_ctx_tokens"]:
            return sess["id"]
        if gap <= c["resume_max_gap_s"] and ctx < c["resume_max_ctx_tokens"]:
            return sess["id"]
        return None

    def prep_py(self, project: str) -> tuple[int, str]:
        """tools/prep.py: Prep without Claude on a normal run. Exit 0 = Prep done; else Claude continues."""
        t0, tail = time.time(), []
        cmd = [sys.executable, os.path.join(ROOT, "tools", "prep.py"), project]
        if self.prompt_file:
            cmd += ["--prompt", self.prompt_file]
        proc = subprocess.Popen(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in proc.stdout:
            line = line.rstrip()
            tail = (tail + [line])[-40:]
            if line:
                self.say("prep", f"prep.py: {one_line(line, 160)}")
        rc = proc.wait()
        self.log("prep", f"prep.py exit {rc}", time.time() - t0)
        return rc, "\n".join(tail)

    def note_file(self) -> str:
        """The one-shot copy a fresh run after a limit or switch gets (pipeline/usage-resume.md)."""
        return os.path.join(self.dir, "resume.md")

    def limit_log_file(self) -> str:
        return os.path.join(self.dir, "limit-log.md")

    def flag_file(self) -> str:
        return os.path.join(self.dir, "limit.flag")

    def write_limit_log(self, stage: str, why: str, keep_agent: bool = False) -> str:
        """The driver's part of the limit log (pipeline/provider-failover.md), from data it already holds. 0 tokens.
        keep_agent: keep what the agent wrote between the markers (only right after a flagged run)."""
        ap = self.load() if not self.dry else {"done": [], "batches": {}}
        pend = ap.get("pending")
        runs = f"Run {ap.get('runs', {}).get(stage, 0)} of this stage, tool call #{self.steps.get(stage, 0)}."
        if pend:
            runs += f" Pending: {pend.get('kind')} {one_line(pend.get('arg') or '', 200)}."
        if self.applying:
            runs += f" Your comment #{self.applying['n']} was being worked on: {one_line(self.applying['text'], 300)}."
        batches = [f"{rel(p)} · {'done' if r.get('rc') == 0 else 'failed rc=' + str(r['rc']) if r.get('rc') is not None else 'started'}"
                   for p, r in ap.get("batches", {}).items()]
        running = [f"{rel(p)} (pid {r.get('pid')}): check with `vt-python tools/job_report.py {rel(os.path.dirname(p))}`"
                   for p, r in ap.get("batches", {}).items() if r.get("pid") and r.get("rc") is None and self.alive(r["pid"])]
        files = sorted(self.project_changes(self.stage_t0)) if not self.dry else []
        old = llog.read(self.limit_log_file())
        model = self.run_info.get("model") or model_for(stage, self.provider)[0]
        text = llog.build(project=rel(self.project), stage=LABEL.get(stage, stage), provider=self.provider,
                          model=model, why=why, done=[LABEL.get(s, s) for s in ap.get("done", [])], runs=runs,
                          batches=batches, running=running, files=files,
                          recent=[c.split(" · ")[0] for c in self.calls[-8:]],
                          keep_agent=llog.agent_part(old) if keep_agent else "")
        if not self.dry:
            llog.write(self.limit_log_file(), text)
        return text

    def write_resume_note(self, stage: str, hit: dict | None) -> str:
        """At a limit: the limit log (driver part refreshed, agent part kept) also becomes the one-shot note."""
        why = (f"{self.provider} {hit['name'].replace('_', '-')} at {hit['util']:.0%}, resets {ul.clock(hit['resets'])}"
               if hit and hit.get("util") is not None else f"{self.provider} usage limit hit")
        note = self.write_limit_log(stage, why, keep_agent=True)
        if not self.dry:
            ul.write_note(self.note_file(), note)
        return note

    def on_windows(self, stage: str, windows: dict) -> None:
        """A usage reading from the running session's stream. At the threshold: raise the flag once, so the agent's
        PostToolUse hook tells it to fill in the limit log and stop (tools/limit_flag.py)."""
        if not windows:
            return
        self.windows = {**self.windows, **windows}
        self.pstate["windows"][self.provider] = self.windows
        hit = pv.over(self.windows, pv.thresholds(self.ulcfg))
        if hit and not self.flagged and not self.dry:
            self.flagged = hit
            self.write_resume_note(stage, hit)
            lf.raise_flag(self.flag_file(), self.provider, hit["name"], hit["util"], rel(self.limit_log_file()))
            self.say(stage, f"⚠ {self.provider} {hit['name'].replace('_', '-')} at {hit['util']:.0%}: "
                            f"asking the agent to write the limit log and stop", "retry")

    def save_pstate(self) -> None:
        """The account-wide provider state. A single-provider run writes only its own provider's entries."""
        if self.dry:
            return
        if self.mode == "both":
            pv.save_state(self.pstate, ROOT)
            return
        disk = pv.load_state(ROOT)
        for key in ("blocked_until", "windows", "why"):
            if self.provider in self.pstate[key]:
                disk[key][self.provider] = self.pstate[key][self.provider]
        pv.save_state(disk, ROOT)

    def limit_sleep(self, seconds: float, provider: str) -> None:
        at = hhmm(time.time() + seconds)
        what = "both providers at their limit" if self.mode == "both" else f"{provider} at its limit"
        self.notify(f"autopilot: {what}",
                    f"{os.path.basename(self.project)}: waiting for {provider}, resumes by itself at {at}")
        self.set_waiting(f"{what}, {provider} resumes at {at}")
        end = time.time() + seconds
        if self.ulcfg.get("offline_work", True):
            try:
                self.offline_work(end)
            except Exception as exc:   # extra work must never end the wait, or the run
                self.say(self.stage or "prep", f"offline work stopped: {exc}", "retry")
            seconds = max(0, end - time.time())
        ui.sleep(seconds, f"usage limit · {provider} at {at} · in", self.ui)
        self.set_waiting(None)

    def offline_work(self, end: float | None = None) -> None:
        """Do what needs no AI (pipeline/offline-work.md): unrun batches here, then Prep of waiting projects. Nothing
        new starts after `end`."""
        if self.dry:
            return
        ap = self.ap if self.ap is not None else self.load()
        stage = self.stage or "prep"
        late = lambda: end is not None and time.time() >= end
        since = self.stage_t0 if self.stage else time.time() - 36 * 3600
        for project in (self.project, twin_of(self.project)):
            if not os.path.isdir(os.path.join(project, "work", "jobs")):
                continue
            ready, held = off.ready_batches(project, ap["batches"], since)
            for why in held:
                self.say(stage, f"offline: left for the AI · {why}", "quiet")
            for path in ready:
                if late():
                    return
                self.say(stage, f"offline: running {rel(path)} while waiting", "run")
                before = ap["batches"].get(path)
                self.batch(ap, project, stage, path, False)
                if ap["batches"][path].get("rc") == 0:
                    ap["batches"][path]["offline"] = True
                    self.offline_notes.append(f"ran {rel(path)}: finished, do not redo it")
                else:   # not counted as one of its two tries: the AI has not seen it yet
                    ap["batches"].pop(path)
                    if before:
                        ap["batches"][path] = before
                    self.offline_notes.append(f"ran {rel(path)}: FAILED, read its job logs")
                self.save(ap)
        waiting = [p for p in off.unprepped(ROOT) if not running_drivers(p)]
        if waiting and ensure_prep_runtime():
            self.say(stage, "offline: Prep runtime not ready, waiting projects skipped", "retry")
            return
        for project in waiting:
            if late():
                return
            self.say(stage, f"offline: Prep of {rel(project)} (no AI)", "run")
            ensure_scaffold(project)
            other = Pilot(project, None, False, providers=self.mode)
            state = other.load()
            rc, _ = other.prep_py(project)
            if rc == 0:   # a failed or half Prep stays unrecorded: its own run redoes what is missing
                state["prep_py"] = 0
                state["done"].append("prep")
                with project_log_lock(project):   # not other.save(): its run still asks which provider to use
                    st = pst.load_state(project)
                    st["autopilot"] = state
                    pst.save_state(project, st)

    def pick_provider(self, stage: str) -> bool:
        """Before a run: block the current provider if it is at its threshold, then choose (stay · switch after a
        live check · wait for the earliest reset; single-provider mode only ever waits). True when the provider changed or a wait happened."""
        now_t = time.time()
        hit = pv.over(self.windows, pv.thresholds(self.ulcfg), now_t)
        if hit:
            if not self.flagged:
                self.write_resume_note(stage, hit)
            pv.block(self.pstate, self.provider, hit, now_t, f"{hit['name']} at {hit['util']:.0%}")
        if not self.pstate["blocked_until"].get(self.provider):
            return False
        before, t0 = self.provider, time.time()
        self.provider = pv.choose(self.pstate, pv.thresholds(self.ulcfg), live=lambda p: pv.LIVE[p](ROOT),
                                  sleep=self.limit_sleep, say=lambda s: self.log(stage, s), root=ROOT,
                                  allowed=pv.PROVIDERS if self.mode == "both" else (self.mode,))
        self.save_pstate()
        with contextlib.suppress(OSError):   # a weekly wait outlives note_max_age_s: the note is still the next run's
            os.utime(self.note_file())
        self.windows = dict(self.pstate["windows"].get(self.provider) or {})
        changed = self.provider != before or time.time() - t0 > 120
        if self.provider != before:
            self.notify("autopilot: provider switch", f"{os.path.basename(self.project)} · {stage}: now on {self.provider}")
        return changed

    def run_claude(self, project: str, stage: str, prompt: str, repair: bool = False,
                   resume: str | None = None, fresh_prompt: str | None = None) -> tuple[str, str]:
        """Run one headless session on the current provider (Claude or Codex); switch or wait at limits.
        Returns (status, argument). A stage run crashing twice is ('CRASH', why); a repair run ends REPAIRED or
        GIVE_UP. resume = a Claude session id to continue (`--resume`); fresh_prompt = the full prompt for the
        fallback fresh run. A limit, a switch, a leftover limit note or a failed resume makes it fresh."""
        changed = self.pick_provider(stage)
        note = ul.take_note(self.note_file(), self.ulcfg)   # also one left by a driver that was stopped at a limit
        if resume and (changed or note or self.provider != "claude"):
            resume = None
        if resume is None and fresh_prompt:
            prompt = fresh_prompt
        base = prompt
        if note:
            prompt += "\n\n" + note
        only = SINGLE_NOTE.get(self.mode)
        if only:
            prompt, base = f"{prompt}\n\n{only}", f"{base}\n\n{only}"
            fresh_prompt = f"{fresh_prompt}\n\n{only}" if fresh_prompt else None
        crashes, safety_retried, model_override = 0, False, None
        while True:
            if self.offline_notes:
                prompt += ("\n\nWhile you were at the usage limit the driver did this without AI:\n- "
                           + "\n- ".join(self.offline_notes))
                self.offline_notes = []
            model, effort = (sonnet(self.provider), None) if repair else model_for(stage, self.provider)
            model = model_override or model
            self.run_info = {"mode": "resumed" if resume else "fresh", "model": model, "provider": self.provider}
            self.flagged = None
            lf.clear_flag(self.flag_file())
            t0 = time.time()
            if self.provider == "codex":
                rc, data, stderr, other = self.stream_codex(prompt, model, effort, stage)
            else:
                cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "stream-json", "--verbose",
                       "--permission-mode", "acceptEdits"]
                if resume:
                    cmd += ["--resume", resume]
                if effort:
                    cmd += ["--effort", effort]
                if self.mode == "claude":
                    cmd += ["--disallowedTools", "Bash(codex:*),Bash(vt-python tools/codex_subagent.py:*)"]
                rc, data, stderr, other = self.stream_claude(cmd, stage)
            secs = time.time() - t0
            result = str(data.get("result") or "")
            failed = rc != 0 or data.get("is_error") or not data
            flagged, self.flagged = self.flagged, None
            stop_failure = ""   # Claude's StopFailure hook (usage_checkpoint.py): a backstop for a missed limit text
            with contextlib.suppress(OSError), open(self.flag_file() + ".stopfailure", encoding="utf-8") as f:
                stop_failure = f.read()
            lf.clear_flag(self.flag_file())
            self.save_pstate()
            if failed and (LIMIT.search(result + stderr + other[-2000:]) or "rate_limit" in stop_failure):
                text = result + " " + stderr + " " + other[-2000:]
                hit = pv.over(self.windows, pv.thresholds(self.ulcfg)) or {
                    "name": "five_hour", "util": 1.0, "resets": int(time.time()) + self.reset_wait(text)}
                self.windows = {**self.windows, hit["name"]: {"util": 1.0, "resets": hit["resets"]}}
                self.log(stage, f"usage limit on {self.provider} ({hit['name']}, resets {ul.clock(hit['resets'])})",
                         secs, data.get("usage"))
                note = self.write_resume_note(stage, hit)
                self.pick_provider(stage)
                ul.take_note(self.note_file(), self.ulcfg)   # used below; a leftover file must not repeat it
                prompt = base + "\n\n(Retry after a usage limit.)\n\n" + note
                resume, model_override = None, None
                continue
            m = self.parse_repair(result) if repair else self.parse_status(result)
            if failed and m is None and resume:   # the session could not be resumed: start fresh
                resume, prompt = None, fresh_prompt or prompt
                self.log(stage, f"resume failed (claude exited {rc}); starting a fresh run", secs, data.get("usage"))
                continue
            creative = pv.model("codex", "creative", ROOT)[0]
            if failed and m is None and self.provider == "codex" and model == creative and not safety_retried:
                # an Astra task ended by safety monitoring can't be resumed: one re-run on the production model
                safety_retried, model_override = True, pv.model("codex", "production", ROOT)[0]
                self.extra_repairs.append({"time": now()[:16], "stage": stage, "step": "codex safety stop?", "n": 1,
                                           "ok": True, "failed": one_line(other or stderr, 300),
                                           "line": f"re-ran once on {model_override}", "scope": "video", "files": [],
                                           "tests": [], "tokens": {}})
                self.log(stage, f"{model} run failed (exit {rc}); re-running once on {model_override}", secs)
                continue
            if failed and m is None:
                crashes += 1
                self.log(stage, f"{self.provider} exited {rc} without a status (attempt {crashes}/2)", secs,
                         data.get("usage"))
                if crashes >= 2:
                    tail = (stderr or result or other)[-300:].strip()
                    if not self.dry:
                        with open(os.path.join(self.dir, "claude-stderr.txt"), "w", encoding="utf-8") as f:
                            f.write(f"{stderr}\n--- result ---\n{result}\n--- other stdout ---\n{other}\n")
                    return ("GIVE_UP" if repair else "CRASH"), f"{self.provider} run failed twice: {tail}"
                continue
            self.usage = data.get("usage") or {}
            self.run_info.update({"usage": self.usage, "cost": data.get("total_cost_usd")})
            self.result = result
            if m:
                status, arg = m.group(1), m.group(2).strip().rstrip(".")
            else:
                status, arg = ("GIVE_UP", "no REPAIRED/GIVE_UP line") if repair else ("CONTINUE", "no status line")
            if flagged:   # it stopped at the threshold: keep its limit log, block the provider before the next run
                self.write_resume_note(stage, flagged)
                pv.block(self.pstate, self.provider, flagged, time.time(), f"{flagged['name']} at {flagged['util']:.0%}")
                self.save_pstate()
                if status not in ("STAGE_DONE", "WAIT_BATCH", "GATE"):
                    status, arg = "CONTINUE", f"usage threshold on {self.provider}; continuing from the limit log"
            self.log(stage, f"{status} {arg}".strip(), secs, data.get("usage"), data.get("total_cost_usd"))
            return status, arg

    def stream_codex(self, prompt: str, model: str, effort: str | None, stage: str) -> tuple[int, dict, str, str]:
        """codex exec --json, one line per tool call from its session log (tools/codex_runner.py)."""
        self.calls = []
        notes = self.codex_notes()
        env = dict(os.environ, VT_AUTOPILOT="1", VT_PROVIDER="codex", VT_PROVIDERS=self.mode,
                   VT_LIMIT_FLAG=os.path.abspath(self.flag_file()))

        def on_tool(name: str, detail: str) -> None:
            call = f"{name}: {one_line(detail, 80)}"
            self.calls.append(f"{call} · {one_line(detail, 200)}")
            self.step(stage, self.tag + call)

        rc, data, stderr, other = cr.stream(cr.command(notes + prompt, model, effort, ROOT), ROOT, env, on_tool,
                                            lambda w: self.on_windows(stage, w),
                                            on_text=lambda t: self.narrate(stage, t) if self.applying
                                            and self.applying["stage"] == stage else None)
        self.run_info.update({"session_id": data.get("session_id"), "ctx": 0, "first_turn": None})
        return rc, data, stderr, other

    @staticmethod
    def codex_notes() -> str:
        """pipeline/provider-notes-codex.md, prepended to every Codex prompt (CLAUDE.md names Claude-only tools)."""
        try:
            with open(os.path.join(ROOT, "pipeline", "provider-notes-codex.md"), encoding="utf-8") as f:
                return f.read().strip() + "\n\n---\n\n"
        except OSError:
            return ""

    def stream_claude(self, cmd: list[str], stage: str) -> tuple[int, dict, str, str]:
        """Run claude -p with stream-json: one line per tool call as it happens.
        Returns (exit code, the result event, stderr, non-JSON stdout lines)."""
        self.calls = []
        proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1,
                                env=dict(os.environ, VT_AUTOPILOT="1", VT_PROVIDER="claude",   # context_guard.py
                                         VT_PROVIDERS=self.mode,
                                         VT_LIMIT_FLAG=os.path.abspath(self.flag_file())))       # usage_checkpoint.py
        err: list[str] = []
        reader = threading.Thread(target=lambda: err.extend(proc.stderr), daemon=True)
        reader.start()
        result: dict = {}
        other: list[str] = []
        info = {**self.run_info, "session_id": None, "ctx": 0, "first_turn": None}
        self.run_info = info
        for raw in proc.stdout:
            line = raw.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                other = (other + [line])[-50:]
                continue
            if not isinstance(ev, dict):
                continue
            if ev.get("session_id"):
                info["session_id"] = ev["session_id"]
            if ev.get("type") == "assistant":
                u = (ev.get("message") or {}).get("usage") or {}
                turn = sum(int(u.get(k) or 0) for k in
                           ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                if turn:   # the context this turn re-read: the last one is the session's size now
                    info["ctx"] = turn
                    if info["first_turn"] is None:
                        info["first_turn"] = turn
                for block in (ev.get("message") or {}).get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "text" and self.applying \
                            and self.applying["stage"] == stage:
                        self.narrate(stage, str(block.get("text", "")))
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        binp = block.get("input") if isinstance(block.get("input"), dict) else {}
                        if block.get("name") == "Read" and str(binp.get("file_path", "")).endswith("pipeline/autopilot.md"):
                            info["reads"] = info.get("reads", 0) + 1   # the driver doc: a stage run should never read it
                        call = tool_line(str(block.get("name", "?")), block.get("input"))
                        inp = block.get("input") if isinstance(block.get("input"), dict) else {}
                        self.calls.append(f"{call} · {one_line(inp.get('command', ''), 200)}")
                        self.step(stage, self.tag + call)
            elif ev.get("type") == "result":
                result = ev
            elif ev.get("type") == "rate_limit_event":
                w = ul.windows_from_event(ev)
                self.on_windows(stage, w)
                if not self.dry:
                    ul.save_snapshot(self.windows, "stream", ROOT)
        rc = proc.wait()
        reader.join(5)
        return rc, result, "".join(err), "\n".join(other)

    @staticmethod
    def parse_repair(result: str):
        lines = [line.replace("`", "").replace("*", "") for line in result.strip().splitlines() if line.strip()]
        for line in reversed(lines):
            m = REPAIR.search(line)
            if m:
                return m
        return None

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
                if datetime.now() - t < timedelta(hours=1):   # the reset just passed: retry soon, not tomorrow
                    return 180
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
        number = rec.get("num") or max((r.get("num", 0) for r in ap["batches"].values()), default=0) + 1
        self.batch_no[path] = number
        name = f"batch {number} {rel(path)}"
        stale = rec.get("offline") and off.changed_after(project, datetime.fromisoformat(rec["finished"]).timestamp())
        if rec.get("sha") == sha and rec.get("rc") == 0 and not stale:
            self.log(stage, f"{name} already done")
        else:
            same = rec.get("sha") == sha
            # fails count per batch file, edits included, so "fails twice" always ends a loop
            rec = {"sha": sha, "fails": rec.get("fails", 0), "num": number,
                   "pid": rec.get("pid") if same else None, "rc": rec.get("rc") if same else None}
            proc = self.bg.get(path)
            launched = bool(rec["pid"]) and rec["rc"] is None   # started earlier, result not read yet
            if proc is not None and not launched:
                # a finished run whose result is already recorded: a re-queue must run the batch again,
                # never replay that old exit code
                self.bg.pop(path, None)
                proc = None
            if proc is None and not launched:
                proc = subprocess.Popen(["bash", os.path.join(ROOT, "tools", "jobs", "batch.sh"), path], cwd=ROOT,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                self.bg[path] = proc
                rec.update({"pid": proc.pid, "rc": None, "started": now()})
                ap["batches"][path] = rec
                self.save(ap)
                self.watch_batch(stage, path, time.time(), proc.pid)
                attempt = f" · attempt {rec['fails'] + 1}/2" if rec["fails"] else ""
                self.log(stage, f"{name} started · {len(batch_jobs(path))} job(s){attempt}"
                                + (" (background)" if background else ""))
            elif path not in self.watch and launched and self.alive(rec["pid"]):   # resumed: report its jobs
                since = datetime.fromisoformat(rec["started"]).timestamp() if rec.get("started") else time.time()
                self.watch_batch(stage, path, since, rec["pid"])
            if background:
                return None
            rc = self.wait_batch(path, rec, proc)
            if rc == 3 and proc is not None:   # another batch holds this folder: wait, then run ours
                time.sleep(60)
                rec["pid"] = None
                self.bg.pop(path, None)
                return self.batch(ap, project, stage, path, background)
            self.unwatch(path)
            self.bg.pop(path, None)
            rec.update({"rc": rc, "finished": now(), "pid": None})
            if rc != 0:
                rec["fails"] = rec.get("fails", 0) + 1
            ap["batches"][path] = rec
            self.save(ap)
            self.log(stage, f"{name} exit {rc}")
            if rc != 0 and rec["fails"] == 1 and self.gpu_failure(path):
                # GPU busy / OOM / CUDA error: re-run once before any Claude session (it counts as failure 1 of 2)
                self.log(stage, f"↻ retry: {name} failed on the GPU; waiting up to {GPU_RETRY_WAIT}s for VRAM, "
                                "then re-running once (no Claude)")
                ap.setdefault("run_stats", []).append({"stage": stage, "kind": "retry", "first": 0, "tokens": 0,
                                                       "cost": 0, "reads": 0})
                self.wait_for_vram(stage)
                return self.batch(ap, project, stage, path, background)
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

    def wait_reply(self, timeout: float | None, other: str = "is a change note", remind=None) -> str | None:
        """A reply typed in this terminal or written to work/autopilot/reply.txt; None on timeout."""
        def moved(end: float | None) -> None:
            self.deadline = end
            if end is None and timeout is not None and self.waiting:
                self.waiting = f"timer stopped, waiting for your comment · {self.waiting}"
            self.write_live()

        os.makedirs(self.dir, exist_ok=True)
        text, source = ui.ask(timeout, self.reply_file(), self.ui, moved if self.waiting else lambda end: None, remind)
        if source == "unsent":
            self.ui.line("   time ran out while you were typing: what you typed counts as your comment", "retry")
        return text

    @staticmethod
    def is_stop(reply: str | None) -> bool:
        return bool(reply) and reply.strip().rstrip(".!").lower() == "stop"

    @staticmethod
    def is_ok(reply: str) -> bool:
        return bool(re.match(r"^\s*(ok|okay|yes|approved?|go)\b[\s.!,]*$", reply, re.I))

    def cut_failure(self, project: str) -> str | None:
        """Cut picture, cut voice and EDL must be the same length before Compose starts."""
        proc = subprocess.run(["vt-python", os.path.join(TOOLS, "cut", "check_cut.py"), "--work",
                               os.path.join(project, "work")], capture_output=True, text=True)
        return None if proc.returncode == 0 else (proc.stdout + proc.stderr).strip()[-600:]

    def sync_failures(self, project: str) -> list[str]:
        """Lip sync of the delivered videos."""
        proc = subprocess.run(["vt-python", os.path.join(TOOLS, "qa", "av_sync.py"), "--project", project],
                              capture_output=True, text=True)
        if proc.returncode == 0:
            return []
        lines = [x for x in proc.stdout.splitlines() if x.startswith("A/V sync FAIL")]
        return lines or [f"A/V sync FAIL: the check could not run: {proc.stderr.strip()[-400:]}"]

    def approve(self, project: str, key: str, note: str, value: str = "approved") -> None:
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "project_state.py"), "record-approval",
                        project, key, value, "--note", note], check=False, capture_output=True)

    @staticmethod
    def storyboard_approved(project: str) -> bool:
        return pst.authoritative_approvals(project)["approvals"]["storyboard"]["approved"]

    def renders(self, project: str, arg: str) -> bool:
        """A WAIT_BATCH that renders the composition (the final render, stills or motion tests)."""
        path, *flags = arg.split() or [""]
        if "--then-next" in flags:
            return True
        try:
            with open(self.resolve(project, path), encoding="utf-8") as f:
                lines = [x for x in f.read().splitlines() if not x.lstrip().startswith("#")]
        except OSError:
            return False
        return bool(RENDERS.search("\n".join(lines)))

    def builds_too_early(self, project: str, stage: str, status: str, arg: str) -> bool:
        """Compose yielded something that comes after the build, with no storyboard approval in log.md."""
        if stage != "compose" or is_twin(project) or self.storyboard_approved(project):
            return False
        return (status == "STAGE_DONE" or (status == "GATE" and arg.split()[:1] == ["motion"])
                or (status == "WAIT_BATCH" and self.renders(project, arg)))

    @staticmethod
    def motion_approved(project: str) -> bool:
        return pst.authoritative_approvals(project)["approvals"]["stills"]["approved"]

    def then_next_too_early(self, project: str, stage: str, status: str, arg: str) -> bool:
        """Compose yielded `WAIT_BATCH <b> --then-next` before GATE motion was approved. --then-next ends the stage, so
        Deliver would start with no render. Case data-05-reranking-filtering-22 (2026-12-21): the stills + motion-test
        batch was yielded this way, Deliver ran A/V sync on a missing video, and Hindi H1 started on an undelivered English."""
        return (stage == "compose" and not is_twin(project) and status == "WAIT_BATCH"
                and "--then-next" in arg.split()[1:] and not self.motion_approved(project))

    def storyboard_gate(self, ap: dict, project: str, stage: str, paths: list[str]) -> tuple[str, str]:
        """No auto-OK: only my reply approves. Returns like gate(); a comment is a revision run, then asked again."""
        if stage in TWIN_STAGES or is_twin(project):
            return "continue", "The Hindi twin has no storyboard gate (it reuses the English storyboard). Continue."
        path = self.resolve(project, paths[0] if paths else "storyboard.md")
        if not os.path.isfile(path):
            return "fix", "GATE storyboard needs work/storyboard.md; have creative-director write it, then yield again."
        if self.storyboard_approved(project):
            return "continue", "The storyboard is approved (log.md). Continue the stage: build from it."
        review = review_section(path)
        if not review and not ap.get("review_asked"):
            ap["review_asked"] = True
            return "fix", ("work/storyboard.md has no '## Review' section: have creative-director add it at the top "
                           "(its Job 1), build nothing, and yield GATE storyboard work/storyboard.md again.")
        cfg = storyboard_config()
        wait = cfg["timeout_s"]
        title = f"COMMENT NEEDED · {self.where(stage)} · storyboard ({os.path.basename(project)})"
        self.notify(title, f"Read: {rel(path)}\n\n{review or '(no Review section: read the whole file)'}"
                    + self.options("approve it; Compose builds", "the named beats are revised, then asked again",
                                   "nothing is approved; autopilot stops" if wait is not None else
                                   f"nothing is approved: it waits (reminder every {ui.clock(cfg['renotify_s'])})",
                                   wait=wait))
        self.set_waiting(f"storyboard approval · {rel(path)} · reply in the autopilot terminal or "
                         f"{rel(self.reply_file())}")
        try:
            reply = self.wait_reply(wait, "is a change note ('stop' stops autopilot)",
                                    (cfg["renotify_s"], lambda: self.notify(
                                        title, f"Still waiting. Read: {rel(path)} · reply in {rel(self.reply_file())}")))
        finally:
            self.set_waiting(None)
        if reply is None:
            self.say(stage, "⌛ no reply to the storyboard → not approved, stopping", "retry")
            return "stop", "Stopped: the storyboard was not approved in time"
        if self.is_stop(reply):
            self.heard(ap, project, stage, "the storyboard", reply, "stopping autopilot")
            return "stop", ""
        ok = self.is_ok(reply)
        self.heard(ap, project, stage, "the storyboard", reply,
                   "storyboard approved" if ok else "revising the beats you named", fix=not ok)
        if ok:
            self.approve(project, "storyboard", "user reply ok in autopilot")
            self.decide(ap, f"{rel(project)} storyboard approved by you")
            return "continue", "The storyboard is approved (log.md). Continue the stage: build from it."
        n = ap["storyboard_rounds"] = ap.get("storyboard_rounds", 0) + 1
        self.approve(project, "storyboard", f"comment round {n}", "pending")
        with project_log_lock(project):
            pst.append_log_line(project, f"**Storyboard round {n}:** {' / '.join(reply.split(chr(10)))}")
        return "fix", (f"The user's comment on the storyboard (round {n}):\n{reply}\n"
                       "Spawn creative-director in Revision mode (not Job 1) with the storyboard path and this comment: "
                       "it revises only the named beats and their Review lines. Build nothing. Then yield "
                       "GATE storyboard work/storyboard.md again.")

    def flag(self, project: str, text: str) -> None:
        """A `!` line for the top of summary.md: something was approved without the user looking at it."""
        path = os.path.join(project, "work", "autopilot", "flags.md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"- ! {text}\n")

    @staticmethod
    def final_qa_failed(project: str) -> bool:
        """The stage recorded `**Final QA:** fail` (no line at all is not a failure)."""
        log = os.path.join(project, "log.md")
        if not os.path.isfile(log):
            return False
        with open(log, encoding="utf-8") as f:
            found = re.findall(r"^\*\*Final QA:\*\*\s*(pass|fail)", f.read(), re.M)
        return bool(found) and found[-1] == "fail"

    @staticmethod
    def repair_gave_up_structurally(ap: dict, stage: str) -> bool:
        """The latest repair of this stage gave up because the fix is outside its scope (a driver or toolkit change)."""
        mine = [r for r in ap.get("repairs", []) if r.get("stage") == stage]
        return bool(mine) and not mine[-1].get("ok") and bool(STRUCTURAL.search(str(mine[-1].get("line", ""))))

    def blocked(self, ap: dict, project: str, stage: str, step: str, reason: str, accept: bool = False) -> int | None:
        """A failure that needs the user: wait GATE_WAIT for a comment, so it never stops a run by itself.
        Silence or 'ok' waives it: a failed check (accept) marks the stage done, anything else re-runs the stage,
        WAIVE_MAX times before the stage is skipped. 'stop' returns the exit code; any other reply is a fix run."""
        if STRUCTURAL.search(reason) or self.repair_gave_up_structurally(ap, stage):
            self.flag(project, f"{SHORT[stage]} · {step} failed and cannot be waived: {one_line(reason, 300)}")
            return self.fail(ap, stage, reason)
        if self.applying and self.applying["stage"] == stage:
            self.comment_report(ap, f"NOT finished: {step} failed")
        self.notify(f"COMMENT NEEDED · {self.where(stage)} · {step} failed",
                    f"Why: {reason}" + self.options("waive it and go on", "fix run with your comment",
                                                    "waived, flagged in the summary"))
        self.set_waiting(f"failed {step} (waived at {hhmm(time.time() + GATE_WAIT)}) · {one_line(reason, 200)} · reply "
                         f"in the autopilot terminal or {rel(self.reply_file())}")
        try:
            reply = self.wait_reply(GATE_WAIT, "is a change note ('stop' stops autopilot)")
        finally:
            self.set_waiting(None)
        ap["gate_errors"] = 0
        about = f"the failed {step}"
        if self.is_stop(reply):
            self.heard(ap, project, stage, about, reply, "stopping autopilot")
            return self.fail(ap, stage, reason)
        if reply and not self.is_ok(reply):
            self.heard(ap, project, stage, about, reply, "starting a fix run with it", fix=True)
            ap["pending"] = {"stage": stage, "kind": "fix",
                             "arg": f"The run failed: {reason}\nThe user's comment:\n{reply}"}
            self.save(ap)
            return None
        if reply is None and NO_REPAIR.search(reason) and stage not in ap.setdefault("voice_retried", []):
            ap["voice_retried"].append(stage)   # the voice gate gets a real retry before it can be waived
            self.heard(ap, project, stage, about, None, "retry 1/1 of the voice gate before any waiver")
            self.decide(ap, f"{rel(project)} {stage} voice gate: retried once (no reply)")
            ap["pending"] = {"stage": stage, "kind": "continue",
                             "arg": f"The last run failed at {step}: {reason}. {VOICE_RETRY}"}
            self.save(ap)
            return None
        n = ap.setdefault("waived", {}).get(stage, 0) + 1
        ap["waived"][stage] = n
        skip = not accept and n > WAIVE_MAX
        outcome = "deemed passed" if accept else "given up on: stage skipped, NOT completed" if skip else "waived"
        how = "your ok" if reply else "no reply"
        then = ("check deemed passed" if accept else "stage skipped, NOT completed" if skip
                else f"waiver {n}/{WAIVE_MAX}: running the stage again")
        self.heard(ap, project, stage, about, reply, then)
        self.flag(project, f"{SHORT[stage]} · {step} failed and was {outcome} ({how}): {one_line(reason, 300)}")
        self.decide(ap, f"{rel(project)} {stage} {step}: {outcome} ({how})")
        if skip:
            ap.setdefault("skipped", []).append(stage)
        if accept or skip:
            self.stage_done(ap, stage)
            ap["pending"] = None
        else:
            ap["pending"] = {"stage": stage, "kind": "continue",
                             "arg": f"The last run failed at {step}: {reason}. {WAIVED}"}
        self.save(ap)
        return None

    def gate(self, ap: dict, project: str, stage: str, arg: str) -> tuple[str, str]:
        """Returns ('done'|'continue'|'fix'|'fail', context)."""
        kind, *paths = arg.split()
        if kind == "storyboard":
            return self.storyboard_gate(ap, project, stage, paths)
        if kind == "rough_cut":
            cut = self.cut_failure(project)
            if cut:
                return "fail", cut
            if len(paths) < 2:
                return "fix", "GATE rough_cut needs <cut transcript> <rough cut video>; yield it again with both."
            tr, media = (self.resolve(project, p) for p in paths[:2])
            out = os.path.join(project, "work", "autopilot", "script_match.json")
            res = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "qa", "script_match.py"),
                                  os.path.join(project, "script.md"), tr, "--media", media, "--json", out,
                                  *(["--romanized"] if stage in TWIN_STAGES else [])],
                                 capture_output=True, text=True)
            line = (res.stdout.strip() or res.stderr.strip()).splitlines()[-1:] or ["no output"]
            self.log(stage, line[0])
            if res.returncode == 2:   # the gate could not run (bad paths): the stage fixes it, twice at most
                ap["gate_errors"] = ap.get("gate_errors", 0) + 1
                if ap["gate_errors"] > 2:
                    return "fail", f"rough-cut gate could not run: {line[0]}"
                return "fix", f"The rough-cut gate could not run: {line[0]}. Yield GATE rough_cut with existing paths."
            ap["gate_errors"] = 0
            if res.returncode == 0:   # the pace rule (CLAUDE.md House numbers): >= 160 wpm or held at 1.3x, with the end card <= 2:59
                words = ["--transcript", tr] if stage in TWIN_STAGES else ["--script", os.path.join(project, "script.md")]
                holds = os.path.join(project, "work", "holds.json")
                pace = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "cut", "pace.py"), "--check", media,
                                       *words, *(["--holds", holds] if os.path.isfile(holds) else [])],
                                      capture_output=True, text=True)
                if pace.returncode == 2:   # 1 = pace.py could not run (no ffprobe, no words): not a fail
                    line = [f"{line[0]} · pace: {pace.stdout.strip()}"]
                    res.returncode = 1
                self.log(stage, f"pace {pace.stdout.strip() or pace.stderr.strip()}")
            if res.returncode == 0:
                m = re.search(r"match (\d\.\d+)", line[0])
                self.approve(project, "rough_cut", f"auto-approved (match {m.group(1) if m else '?'})")
                self.decide(ap, f"{rel(project)} rough_cut=auto-approved: {line[0]}")
                return "done", ""
            self.notify(f"COMMENT NEEDED · {self.where(stage)} · rough cut ({os.path.basename(project)})",
                        f"Why: {line[0]}\nWatch:  {rel(media)}\nReport: {rel(out)}"
                        + self.options("approve the rough cut", "fix run with your change note",
                                       "approved, flagged in the summary"))
            self.set_waiting(f"rough-cut gate (auto-OK at {hhmm(time.time() + GATE_WAIT)}; {line[0]}) · rough cut "
                             f"{rel(media)} · reply in the autopilot terminal or {rel(self.reply_file())}")
            try:
                reply = self.wait_reply(GATE_WAIT)
            finally:
                self.set_waiting(None)
            if self.is_stop(reply):
                self.heard(ap, project, stage, "the rough cut", reply, "stopping autopilot")
                return "stop", ""
            then = ("approved on silence" if reply is None else "rough cut approved" if self.is_ok(reply)
                    else "re-cutting with your change note")
            self.heard(ap, project, stage, "the rough cut", reply, then,
                       fix=reply is not None and not self.is_ok(reply))
            if reply is None:
                self.approve(project, "rough_cut", f"auto-approved (timeout; {line[0]})")
                self.decide(ap, f"{rel(project)} rough_cut=auto-approved (timeout): {line[0]}")
                self.flag(project, f"rough cut auto-approved although the script match failed: {line[0]} · "
                                   f"watch {rel(media)}, report {rel(out)}")
                return "done", ""
            if self.is_ok(reply):
                self.approve(project, "rough_cut", "user reply ok in autopilot")
                self.decide(ap, f"{rel(project)} rough_cut approved by you after: {line[0]}")
                return "done", ""
            return "fix", (f"The user's change note on the rough cut (script match: {line[0]}):\n{reply}\n"
                           "Apply it, re-render the rough cut, and yield GATE rough_cut again.")
        if kind == "motion" and is_twin(project):
            return "continue", "A Hindi twin reuses the English motion tests: no gate. Continue the stage: the full render."
        if kind == "motion":
            clips = [rel(self.resolve(project, p)) for p in paths]
            self.notify(f"COMMENT NEEDED · {self.where(stage)} · motion tests ({os.path.basename(project)})",
                        "Watch:\n  " + "\n  ".join(clips)
                        + self.options("approve, then the final render", "fix run with your change note",
                                       "approved"))
            self.set_waiting(f"motion gate (auto-OK at {hhmm(time.time() + GATE_WAIT)}) · {' '.join(clips)}")
            try:
                reply = self.wait_reply(GATE_WAIT)
            finally:
                self.set_waiting(None)
            if self.is_stop(reply):
                self.heard(ap, project, stage, "the motion tests", reply, "stopping autopilot")
                return "stop", ""
            self.heard(ap, project, stage, "the motion tests", reply,
                       "approved on silence" if reply is None else "motion tests approved" if self.is_ok(reply)
                       else "re-rendering the tests with your change note",
                       fix=reply is not None and not self.is_ok(reply))
            if reply is None or self.is_ok(reply):
                how = "auto-approved (timeout)" if reply is None else "user reply ok in autopilot"
                self.approve(project, "stills", how)
                self.decide(ap, f"{rel(project)} motion={how}")
                return "continue", "The motion tests are approved. Continue the stage: the full render."
            return "fix", (f"The user's change note on the motion tests:\n{reply}\n"
                           "Apply it, re-render the tests, and yield GATE motion again.")
        return "fix", f"Unknown gate '{kind}'. Use GATE rough_cut …, GATE storyboard … or GATE motion …"

    def final_gate(self, ap: dict, stage: str) -> str | None:
        """Before H2: the English video needs a final approval (tools/twin/gate.py). H1 runs without it, so I can
        watch the English video while the Hindi cut is made; no reply in GATE_WAIT approves it. Returns None when
        approved, "" when my change note queued a fix run on the English deliver stage, else why it stopped."""
        if pst.authoritative_approvals(self.project)["approvals"]["final"]["approved"]:
            return None
        main = sorted(f for f in os.listdir(os.path.join(self.project, "out"))
                      if f.endswith("_9x16.mp4") and "-hindi" not in f and "trailer" not in f) \
            if os.path.isdir(os.path.join(self.project, "out")) else []
        video = rel(os.path.join(self.project, "out", main[0])) if main else rel(os.path.join(self.project, "out"))
        self.notify(f"COMMENT NEEDED · {self.where(stage)} · final approval ({os.path.basename(self.project)})",
                    f"Watch: {video}" + self.options("approve it; the Hindi H2 starts", "fix run on the English video, then asked again",
                                                     "approved, flagged in the summary"))
        self.set_waiting(f"final gate (auto-OK at {hhmm(time.time() + GATE_WAIT)}) · watch {video} · reply in the "
                         f"autopilot terminal or {rel(self.reply_file())}")
        try:
            reply = self.wait_reply(GATE_WAIT, "is a change note ('stop' stops autopilot)")
        finally:
            self.set_waiting(None)
        if reply is not None and not self.is_ok(reply) and not self.is_stop(reply):
            self.heard(ap, self.project, "deliver", "the English final", reply,
                       "fix run on the English video with your comment", fix=True)
            ap["done"] = [s for s in ap.get("done", []) if s != "deliver"]
            ap["pending"] = {"stage": "deliver", "kind": "fix",
                             "arg": f"The user's change note on the English final:\n{reply}\nApply it, re-render what it "
                                    "changes, re-run the checks it touches and record the Final QA result."}
            self.save(ap)
            return ""
        self.heard(ap, self.project, stage, "the English final", reply,
                   "approved on silence" if reply is None else "final approved" if self.is_ok(reply)
                   else "stopping autopilot")
        if reply is None:
            self.approve(self.project, "final", "auto-approved (timeout)")
            self.decide(ap, f"{rel(self.project)} final=auto-approved (timeout) before H2")
            self.flag(self.project, f"English final approved unwatched (timeout); the Hindi twin is built on {video}")
            return None
        if self.is_ok(reply):
            self.approve(self.project, "final", "user reply ok in autopilot (final gate before H2)")
            self.decide(ap, f"{rel(self.project)} final approved by you before H2")
            return None
        return f"final approval refused before H2: {one_line(reply, 300)}"

    # ---------- self-repair (pipeline/autopilot.md → Repair) ----------

    def gpu_failure(self, batch_path: str) -> bool:
        """A failed job's .log tail shows GPU busy / OOM / a CUDA error: worth one driver re-run, no Claude."""
        for path in self.failed_logs(batch_path):
            try:
                with open(path, "rb") as f:
                    f.seek(0, os.SEEK_END)
                    f.seek(max(0, f.tell() - 20000))
                    if GPU_ERROR.search(f.read().decode("utf-8", "replace")):
                        return True
            except OSError:
                continue
        return False

    @staticmethod
    def gpu_free_mb() -> int:
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=20).stdout
            return int(re.sub(r"\D", "", out.splitlines()[0]))
        except (OSError, ValueError, IndexError, subprocess.SubprocessError):
            return 0

    def wait_for_vram(self, stage: str) -> None:
        need = int(os.environ.get("VT_GPU_NEED_MB", "2000"))   # same meaning as tools/jobs/gpu_or_cpu.sh
        end = time.time() + GPU_RETRY_WAIT
        while self.gpu_free_mb() < need and time.time() < end:
            time.sleep(5)

    def failed_logs(self, batch_path: str) -> list[str]:
        jobs_dir = os.path.dirname(batch_path)
        return [os.path.join(jobs_dir, f"{jid}.log") for jid, _ in batch_jobs(batch_path)
                if (job_status(jobs_dir, jid, 0) or {}).get("state") == "failed"]

    def projects(self) -> list[str]:
        return [rel(os.path.abspath(p)) + "/" for p in (self.project, twin_of(self.project))]

    def project_changes(self, since: float) -> list[str]:
        """Files under this project (and its twin) written during the repair, raw/ included so it is caught."""
        out = []
        for proj in (self.project, twin_of(self.project)):
            mine = (os.path.join(proj, "work", "autopilot"), os.path.join(proj, "project-state.json"),
                    os.path.join(proj, "log.md.lock"))   # the driver's own files
            for dirpath, dirs, files in os.walk(proj):
                dirs[:] = [d for d in dirs if d not in ("node_modules", ".cache", ".git")]
                for name in files:
                    full = os.path.join(dirpath, name)
                    if full.startswith(mine):
                        continue
                    try:
                        if os.path.getmtime(full) >= since:
                            out.append(rel(os.path.abspath(full)))
                    except OSError:
                        pass
        return out

    def protected_snapshot(self) -> dict[str, bytes | None]:
        """Small files a repair may never change, saved so they can be put back."""
        paths = ["tools/autopilot.py", "tools/autopilot_ui.py", ".claude/settings.json", ".claude/settings.local.json", "CLAUDE.md", "brand.md"]
        paths += [p + "script.md" for p in self.projects()]
        snap = {}
        for p in paths:
            full = os.path.join(ROOT, p)
            try:
                with open(full, "rb") as f:
                    snap[p] = f.read()
            except OSError:
                snap[p] = None
        return snap

    def put_back(self, path: str, snap: dict, before: dict) -> bool:
        """Undo a repair's edit to a protected file. False when it can't be undone safely."""
        full = os.path.join(ROOT, path)
        if path in snap:
            if snap[path] is None:
                if os.path.isfile(full):
                    os.remove(full)
            else:
                with open(full, "wb") as f:
                    f.write(snap[path])
            return True
        if path.startswith("projects/"):
            return False
        if path not in before:   # clean before the repair: git has the old version, or it is new
            tracked = git("ls-files", "--error-unmatch", "--", path).returncode == 0
            if tracked:
                return git("checkout", "--", path).returncode == 0
            if os.path.isfile(full):
                os.remove(full)
            return True
        return False

    def repair_prompt(self, project: str, stage: str, step: str, reason: str, logs: list[str]) -> str:
        handoff = section(os.path.join(project, "log.md"), "### Handoff", 3000) or "(no handoff yet)"
        rules = section(os.path.join(ROOT, "pipeline", "autopilot.md"), "## Repair", 5000)
        logs = [rel(os.path.abspath(p)) for p in logs if os.path.exists(p)]
        return (f"Autopilot repair run for {rel(project)}. Something failed; find the cause and fix it, nothing else.\n\n"
                f"Stage: {LABEL[stage]} · failed step: {step}\nWhat failed: {reason[:1500]}\n"
                f"Failing logs (read only their tails, e.g. `tail -60`): {', '.join(logs) or 'none'}; also "
                f"{rel(os.path.join(self.dir, 'log.txt'))} (tail).\n\nThe latest handoff:\n{handoff}\n\n{rules}\n\n"
                f"This project: {', '.join(self.projects())}. Nobody is watching: never ask. End with exactly one "
                f"line: REPAIRED <cause → fix · video|global> or GIVE_UP <why>.")

    def repair(self, ap: dict, project: str, stage: str, step: str, reason: str, logs: list[str] = ()) -> bool:
        """The smoke alarm: one Sonnet run to fix a failure. True when the failed step should be re-run."""
        if self.dry or NO_REPAIR.search(reason) or STRUCTURAL.search(reason):
            return False
        ap["session"] = None   # never resume across a repair run
        key = f"{stage}:{step}"
        n = self.repairs.get(key, 0) + 1
        if n > REPAIR_MAX:
            return False
        self.repairs[key] = n
        self.say(stage, f"🔧 repair {n}/{REPAIR_MAX} · {step} · {one_line(reason, 120)}", "retry")
        before, snap, t0 = git_dirty(), self.protected_snapshot(), time.time()
        logs = list(logs) + [os.path.join(self.dir, "claude-stderr.txt")] * ("claude" in step)
        self.tag = "🔧 "
        try:
            status, arg = self.run_claude(project, stage, self.repair_prompt(project, stage, step, reason, logs), True)
            self.record_run(ap, stage, "repair")
        finally:
            self.tag = ""
        after = git_dirty()
        toolkit = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p)
                         and not p.startswith("projects/"))
        files = toolkit + sorted(self.project_changes(t0))
        own = self.projects()
        bad = [p for p in files if FORBIDDEN.search(p) or not (p.startswith(GLOBAL_DIRS) or p.startswith(tuple(own)))]
        if bad:
            stuck = [p for p in bad if not self.put_back(p, snap, before)]
            status, arg = "GIVE_UP", (f"edited files outside its scope (put back: {', '.join(sorted(set(bad) - set(stuck))) or 'none'}"
                                      + (f"; NOT undone: {', '.join(stuck)}" if stuck else "") + f"). Its line: {arg}")
        ok = status == "REPAIRED"
        scope = "global" if any(p.startswith(GLOBAL_DIRS) for p in files if p not in bad) else "video"
        ap.setdefault("repairs", []).append({
            "time": now()[:16], "stage": stage, "step": step, "n": n, "ok": ok, "failed": reason, "line": arg,
            "scope": scope, "files": ([p for p in files if p not in bad] if ok else files)[:40],
            "tests": [c.split(" · ", 1)[-1] for c in self.calls if TEST_CMD.search(c)][:8],
            "tokens": {"in": self.usage.get("input_tokens", 0), "out": self.usage.get("output_tokens", 0)}})
        self.save(ap)
        self.say(stage, f"🔧 repair {n}/{REPAIR_MAX} {'worked' if ok else 'gave up'} · {one_line(arg, 140)}",
                 "ok" if ok else "fail")
        return ok

    def autofix(self, ap: dict) -> None:
        """After a finished run: commit the global repairs' toolkit files on autofix/<project>-<date> and open a PR."""
        files = sorted({f for r in ap.get("repairs", []) if r["ok"] and r["scope"] == "global"
                        for f in r["files"] if f.startswith(GLOBAL_DIRS)})
        if not files or ap.get("autofix"):
            return
        start = ap.get("git_start") or {}
        if not start.get("clean"):
            ap["autofix"] = {"files": files, "note": "the toolkit had other uncommitted changes when the run started: "
                                                      "review and commit these files by hand"}
            self.save(ap)
            return
        name = os.path.basename(self.project)
        branch = f"autofix/{name}-{datetime.now().strftime('%Y-%m-%d')}"
        body = "\n".join(f"- {r['stage']} · {r['step']}: {r['line']}" for r in ap["repairs"]
                         if r["ok"] and r["scope"] == "global")
        steps = [("switch", "-c", branch), ("add", "-A", "--", *files),
                 ("commit", "-m", f"Autopilot repairs from {name}\n\n{body}", "--", *files),
                 ("push", "-u", "origin", branch)]
        rec = {"files": files, "branch": branch}
        for args in steps:
            res = git(*args)
            if res.returncode != 0:
                rec["note"] = f"git {args[0]} failed: {(res.stderr or res.stdout).strip()[-300:]}"
                break
        else:
            pr = subprocess.run(["gh", "pr", "create", "--head", branch, "--title", f"Autopilot repairs from {name}",
                                 "--body", f"Toolkit fixes made by autopilot repair runs (never merged by the driver):"
                                           f"\n\n{body}"], cwd=ROOT, capture_output=True, text=True)
            rec["pr"] = pr.stdout.strip().splitlines()[-1] if pr.returncode == 0 and pr.stdout.strip() else None
            if not rec["pr"]:
                rec["note"] = f"pushed {branch}; gh pr create failed: {pr.stderr.strip()[-300:]}"
        if start.get("branch") and git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip() != start["branch"]:
            res = git("switch", start["branch"])
            if res.returncode != 0:
                rec["note"] = (rec.get("note", "") + f"; could not switch back to {start['branch']}: "
                               f"{res.stderr.strip()[-200:]}").lstrip("; ")
        ap["autofix"] = rec
        self.save(ap)

    # ---------- the loop ----------

    def next_step(self, ap: dict):
        for project, stage in plan(self.project):
            if stage not in ap["done"]:
                return project, stage
        return None

    def dry_run(self, ap: dict) -> int:
        print(f"Autopilot plan for {rel(self.project)} (dry run, nothing runs):")
        print(f"  {mode_line(self.mode, self.provider)}" + ("" if self.chosen else " (default; asked at launch)"))
        if ap.get("pending"):
            p = ap["pending"]
            print(f"  resume: {p['stage']} · {p['kind']} {p.get('arg', '')}".rstrip())
        for project, stage in plan(self.project):
            model, effort = model_for(stage, self.provider)
            mark = "done" if stage in ap["done"] else "todo"
            who = (f"tools/prep.py (then {model} only if it stops)" if stage == "prep" and "prep_py" not in ap
                   else f"{model}{f' ({effort})' if effort else ''}")
            print(f"  [{mark}] {rel(project)} · {LABEL[stage]} · {who}")
        print("  gate with no auto-OK: storyboard approval (Compose; it waits for your reply)")
        print(f"  gates (auto-OK after {GATE_WAIT // 60} min without a reply): rough cut (only if the script match "
              f"fails) · motion tests · final approval (before the Hindi H2). Unanswered failures are waived.")
        return 0

    def run(self) -> int:
        ap = self.load()
        if self.dry:
            return self.dry_run(ap)
        self.ap = ap
        os.makedirs(self.dir, exist_ok=True)
        self.ui.animate = sys.stdout.isatty()
        self.batch_no = {p: r["num"] for p, r in ap["batches"].items() if r.get("num")}
        self.applying = ap.get("applying")
        order = plan(self.project)
        self.banner(f"AUTOPILOT · {rel(self.project)} · {datetime.now():%Y-%m-%d %H:%M}")
        self.ui.line(f"   {mode_line(self.mode, self.provider)}")
        self.save(ap)
        for n, (_, s) in enumerate(order, 1):
            mark, style = ("✔ done", "ok") if s in ap["done"] else ("· to do", "quiet")
            self.ui.line(f"   {n}/{len(order)} {NAME[s]:<34} {mark}", style)
        threading.Thread(target=self.ticker, daemon=True).start()
        if "git_start" not in ap:   # for the autofix PR: only when the toolkit was clean when the run began
            ap["git_start"] = {"clean": not git("status", "--porcelain").stdout.strip(),
                               "branch": git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()}
            self.save(ap)
        stalls = 0
        while True:
            step = self.next_step(ap)
            if step is None:
                self.autofix(ap)
                self.summary(ap, "Finished")
                return 0
            project, stage = step
            refused = twin_problems(project, stage)
            if refused:
                why = "Hindi twin gate refused: " + "; ".join(refused)
                self.flag(project, f"{SHORT[stage]} · {why} · run stopped before any stage run; fix it, then re-run the command")
                return self.fail(ap, stage, why)
            if stage == "hindi-h2":
                why = self.final_gate(ap, stage)
                if why == "":
                    continue
                if why:
                    return self.fail(ap, stage, why)
            self.enter_stage(ap, stage)
            pend = ap.get("pending") if (ap.get("pending") or {}).get("stage") == stage else None
            if pend and pend["kind"] == "batch":
                ctx = self.batch(ap, project, stage, pend["arg"], False)
                if ctx and ctx.startswith("FAILED_TWICE"):
                    why = f"batch failed twice: {ctx.split(' ', 1)[1]}"
                    if self.repair(ap, project, stage, os.path.basename(pend["arg"]), why, self.failed_logs(pend["arg"])):
                        ap["batches"][pend["arg"]]["fails"] = 1   # the repaired batch gets one more try
                        self.save(ap)
                        continue
                    step_name = os.path.basename(pend["arg"])
                    rc = self.blocked(ap, project, stage, step_name, self.why(stage, step_name, why))
                    if rc is not None:
                        return rc
                    continue
                pend = {"stage": stage, "kind": "continue", "arg": ctx, "resume_ok": True}
            elif pend and pend["kind"] == "gate":
                gate_pend = dict(pend)
                result, ctx = self.gate(ap, project, stage, pend["arg"])
                if result == "stop":   # the gate stays pending, so a re-run asks again
                    self.summary(ap, ctx or f"Stopped by you at {self.where(stage)}")
                    return 1
                if result == "fail":   # the gate's tool errored (not a gate waiting for the user)
                    step_name = f"gate {pend['arg'].split()[0] if pend['arg'].split() else '?'}"
                    logs = [os.path.join(project, "work", "autopilot", "script_match.json")]
                    if self.repair(ap, project, stage, step_name, ctx, logs):
                        ap["pending"], ap["gate_errors"] = gate_pend, 0
                        self.save(ap)
                        continue
                    rc = self.blocked(ap, project, stage, step_name, self.why(stage, step_name, ctx), accept=True)
                    if rc is not None:
                        return rc
                    if stage in ap["done"] and step_name == "gate rough_cut":
                        self.approve(project, "rough_cut", "auto-approved (gate failed; waived, no reply)")
                    continue
                if result == "done":
                    self.stage_done(ap, stage)
                    ap["pending"] = None
                    self.save(ap)
                    continue
                pend = {"stage": stage, "kind": result, "arg": ctx}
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
            self.mark_stage(project, stage)
            if stage == "prep" and "prep_py" not in ap:   # deterministic Prep first; Claude only if it stops
                rc, out = self.prep_py(project)
                ap["prep_py"] = rc
                self.save(ap)
                if rc == 0:
                    self.stage_done(ap, stage)
                    ap["pending"] = None
                    self.save(ap)
                    continue
                extra = (f"tools/prep.py ran first and stopped (exit {rc}). Its last lines:\n{out}\n\nContinue Prep "
                         "from there: keep what it finished (script.md, batch files, cleaned WAVs, reports, transcripts) "
                         "and do only the rest.\n\n" + extra)
            run_start = time.time()
            ap.setdefault("runs", {})[stage] = run = ap.get("runs", {}).get(stage, 0) + 1
            why = {None: "first run", "fix": "fix run", "continue": "continuation"}.get((pend or {}).get("kind"),
                                                                                      "continuation")
            self.say(stage, f"▶ run {run} · {why if run > 1 or pend else 'first run'} · {self.provider} "
                            f"{model_for(stage, self.provider)[0]}", "run")
            sid = self.resume_id(ap, stage, pend)
            full = self.stage_prompt(project, stage, ap, extra)
            ap["session"] = None   # a session is kept only by a run that yields WAIT_BATCH (below)
            if sid:
                status, arg = self.run_claude(project, stage, self.stage_prompt(project, stage, ap, extra, True),
                                              resume=sid, fresh_prompt=full)
            else:
                status, arg = self.run_claude(project, stage, full)
            mode = self.run_info.get("mode", "fresh")
            self.record_run(ap, stage, "fix" if (pend or {}).get("kind") == "fix"
                            else "resumed" if mode == "resumed" else "continue" if pend else "fresh")
            self.say(stage, f"  ↳ {mode}" + (f" session {sid[:8]}" if mode == "resumed" else ""), "quiet")
            ap.setdefault("steps", {})[stage] = self.steps.get(stage, 0)
            self.save(ap)
            self.write_limit_log(stage, f"refreshed after run {run} ({status} {one_line(arg, 80)})".strip())
            if self.builds_too_early(project, stage, status, arg):
                n = ap["early_yields"] = ap.get("early_yields", 0) + 1
                yielded = f"{status} {arg}".strip()
                self.say(stage, f"✖ {yielded} refused: the storyboard is not approved", "retry")
                if n > EARLY_MAX:
                    return self.fail(ap, stage, f"Compose keeps yielding '{yielded}' without storyboard=approved")
                ap["pending"] = {"stage": stage, "kind": "fix", "arg":
                                 f"'{yielded}' was refused: storyboard not approved. Build and render nothing. Have "
                                 "work/storyboard.md written (with its ## Review section), then yield "
                                 "GATE storyboard work/storyboard.md."}
                self.save(ap)
                continue
            if self.then_next_too_early(project, stage, status, arg):
                n = ap["early_yields"] = ap.get("early_yields", 0) + 1
                self.say(stage, "✖ --then-next refused: GATE motion is not approved yet", "retry")
                if n > EARLY_MAX:
                    return self.fail(ap, stage, "Compose keeps yielding --then-next before the motion gate")
                ap["pending"] = {"stage": stage, "kind": "fix", "arg":
                                 "`WAIT_BATCH --then-next` is only for the final render batch, after GATE motion is "
                                 "approved. Yield the stills/motion-test batch as plain `WAIT_BATCH <batch>` (no flag), "
                                 "then `GATE motion <clips>`, then write the final render batch and yield it with "
                                 "--then-next."}
                self.save(ap)
                continue
            then_next = status == "WAIT_BATCH" and "--then-next" in arg.split()[1:]
            if self.applying and self.applying["stage"] == stage and (status in ("GATE", "STAGE_DONE") or then_next):
                self.comment_report(ap, "fix run finished, asking you to check it" if status == "GATE"
                                    else "fix run finished")
            if (status == "STAGE_DONE" or then_next) and stage in SYNC_STAGES:
                if then_next:   # the last stage's renders must exist before they can be measured
                    status, arg = "WAIT_BATCH", arg.split()[0]
                else:
                    bad = self.sync_failures(project)
                    while bad and self.repair(ap, project, stage, "A/V sync", " | ".join(bad)):
                        bad = self.sync_failures(project)
                    problems = [self.why(stage, "A/V sync", " | ".join(bad))] if bad else []
                    qa = self.final_qa_failed(project)
                    if qa and stage not in ap.setdefault("qa_retried", []):   # one retry before asking
                        ap["qa_retried"].append(stage)
                        self.say(stage, "↻ final QA recorded fail → retry 1/1 before asking you", "retry")
                        ap["pending"] = {"stage": stage, "kind": "continue", "arg":
                                         "Final QA recorded fail. Retry once: fix only what log.md says failed, then "
                                         "re-run only the failed checks, not the whole QA (earlier passes stand). If "
                                         "the fix needs a re-render, also check what that change touched. Record the "
                                         "Final QA result."}
                        self.save(ap)
                        stalls = 0
                        continue
                    if qa:
                        problems.append(f"{rel(project)} recorded Final QA: fail (see its log.md)")
                    if problems:
                        step_name = " + ".join(x for x, hit in (("A/V sync", bad), ("final QA", qa)) if hit)
                        # A missing main render is never waivable. Case data-05-reranking-filtering-22 (2026-12-21):
                        # a silent waiver of "missing out/<name>_9x16.mp4" marked Deliver done with no video, then the
                        # Hindi twin gate (tools/twin/gate.py --h1) refused and the run died on H1. Re-run Deliver up
                        # to WAIVE_MAX times, then stop the run at this stage. Other failures still go to blocked().
                        if any("missing" in b for b in bad):
                            n = ap.setdefault("missing_render", {}).get(stage, 0) + 1
                            ap["missing_render"][stage] = n
                            reason = " | ".join(problems)
                            self.flag(project, f"{SHORT[stage]} · main render missing, not waived (try {n}/{WAIVE_MAX}): "
                                               f"{one_line(reason, 300)}")
                            if n > WAIVE_MAX:
                                return self.fail(ap, stage, f"main render still missing after {WAIVE_MAX} re-runs: {reason}")
                            ap["pending"] = {"stage": stage, "kind": "continue", "arg":
                                             f"The main video is missing: {reason}. Find why it was never rendered "
                                             "(e.g. a failed motion test or render batch), fix that, render it, then "
                                             "re-run QA and record the Final QA result. Do not yield STAGE_DONE without it."}
                            self.save(ap)
                            stalls = 0
                            continue
                        rc = self.blocked(ap, project, stage, step_name, " | ".join(problems), accept=True)
                        if rc is not None:
                            return rc
                        if qa and stage in ap["done"]:   # tools/twin/gate.py reads this line
                            with project_log_lock(project):
                                pst.append_log_line(project, "**Final QA:** pass (waived by autopilot; see flags)")
                        stalls = 0
                        continue
            if status == "STAGE_DONE":
                self.stage_done(ap, stage)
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
                    self.stage_done(ap, stage)
                    ap["pending"] = None
                else:
                    ap["pending"] = {"stage": stage, "kind": "batch", "arg": self.resolve(project, parts[0])}
                    if self.run_info.get("session_id"):
                        ap["session"] = {"id": self.run_info["session_id"], "stage": stage, "ended_at": time.time(),
                                         "ctx": self.run_info.get("ctx") or 1 << 60}
                stalls = 0
            elif status == "GATE":
                ap["pending"] = {"stage": stage, "kind": "gate", "arg": arg}
                stalls = 0
            elif status == "FAIL":
                if not self.repair(ap, project, stage, "stage run", arg):
                    rc = self.blocked(ap, project, stage, "stage run", self.why(stage, "stage run", arg))
                    if rc is not None:
                        return rc
                    stalls = 0
                    continue
                ap["pending"] = {"stage": stage, "kind": "continue",
                                 "arg": f"The last run stopped with FAIL: {arg}. A repair run fixed it "
                                        f"({ap['repairs'][-1]['line']}); redo the step that failed and continue."}
                stalls = 0
            elif status == "CRASH":   # claude -p crashed twice: the same run is retried after a repair
                if not self.repair(ap, project, stage, "claude -p", arg):
                    rc = self.blocked(ap, project, stage, "claude -p", self.why(stage, "claude -p", arg))
                    if rc is not None:
                        return rc
                    stalls = 0
                    continue
            else:   # CONTINUE (context handoff) or no status line: a stall only if the run changed no work file
                stalls = 0 if self.changed_since(project, run_start) else stalls + 1
                if stalls:
                    self.say(stage, f"↻ no work file changed · stall {stalls}/{MAX_CONTINUES}", "retry")
                if stalls >= MAX_CONTINUES:
                    why = f"{MAX_CONTINUES} runs in a row ended without progress ({arg})"
                    if not self.repair(ap, project, stage, "CONTINUE loop", why):
                        rc = self.blocked(ap, project, stage, "CONTINUE loop", self.why(stage, "CONTINUE loop", why))
                        if rc is not None:
                            return rc
                        stalls = 0
                        continue
                    stalls = 0
                ap["pending"] = {"stage": stage, "kind": "continue",
                                 "arg": "The previous run handed off mid-stage; pick up from its handoff."}
            self.save(ap)

    @staticmethod
    def changed_files(project: str, t0: float):
        """Files a run made or changed. log.md, state, prompts, logs and the driver's own files don't count."""
        skip_dirs = {"node_modules", ".git", "raw", "assets", ".cache", "__pycache__"}
        skip_work = {"autopilot", "logs", "prompts", "metrics", "context"}
        skip_files = {"log.md", "log.md.lock", "project-state.json"}
        for root, dirs, files in os.walk(project):
            here = os.path.relpath(root, project)
            dirs[:] = [d for d in dirs if d not in skip_dirs and not (here == "work" and d in skip_work)]
            for name in files:
                if here == "." and name in skip_files:
                    continue
                try:
                    if os.path.getmtime(os.path.join(root, name)) > t0:
                        yield rel(os.path.join(root, name))
                except OSError:
                    continue

    @classmethod
    def changed_since(cls, project: str, t0: float) -> bool:
        """Progress test for a CONTINUE: a run that only rewrites its handoff has not moved."""
        return next(cls.changed_files(project, t0), None) is not None

    def why(self, stage: str, step: str, reason: str) -> str:
        n = self.repairs.get(f"{stage}:{step}", 0)
        return reason + (f" (after {n} repair run{'s' * (n > 1)}; see Repairs in summary.md)" if n else "")

    def fail(self, ap: dict, stage: str, reason: str) -> int:
        with self.lock:
            self.stage = None
            self.write_live()
        ap["pending"] = {"stage": stage, "kind": "fail", "arg": reason}
        ap["gate_errors"] = 0
        self.save(ap)
        self.notify(f"stopped at {stage}", f"FAIL {reason}\nFix it, then run the same command again.")
        self.summary(ap, f"Stopped at {stage}: {reason}")
        return 1


def show_status(project: str) -> int:
    """`--status`: read-only, safe from another tab while autopilot runs."""
    d = os.path.join(project, "work", "autopilot")
    live = {}
    try:
        with open(os.path.join(d, "live.json"), encoding="utf-8") as f:
            live = json.load(f)
    except (OSError, ValueError):
        pass
    running = bool(live.get("pid")) and Pilot.alive(int(live["pid"]))
    print(ui.paint(f"Autopilot · {rel(project)}", "stage"))
    if running and live.get("stage"):
        mins = int((time.time() - live.get("stage_started", time.time())) // 60)
        print(f"Running (pid {live['pid']}) · Stage {live.get('where') or live['stage']} "
              f"({live.get('label') or live['stage']}) · {mins} min")
    elif running:
        print(f"Running (pid {live['pid']}) · between stages")
    else:
        print("Not running" + (f" (last driver pid {live['pid']})" if live.get("pid") else ""))
    ap = pst.load_state(project).get("autopilot") or {}
    if running and live.get("waiting"):
        print(ui.paint(f"Waiting: {live['waiting']}", "ask"))
        if live.get("deadline"):
            left = live["deadline"] - time.time()
            print(f"  {ui.countdown(max(0, left), max(GATE_WAIT, left))} left to comment")
    elif ap.get("pending") and ap["pending"].get("kind") in ("gate", "fail"):
        p = ap["pending"]
        print(f"Pending: {p['stage']} · {p['kind']} {one_line(p.get('arg') or '', 200)}")
    note = ap.get("applying")
    if note:
        print(ui.paint(f"Implementing your comment {note['n']}: {one_line(note['text'], 160)}", "reply"))
    print(mode_line(ap.get("providers"), (running and live.get("provider")) or ap.get("provider")))
    print(f"Stages done: {', '.join(ap.get('done') or []) or 'none'}")
    reps = ap.get("repairs") or []
    if reps:
        last = reps[-1]
        print(f"Repairs so far: {len(reps)} ({sum(r['ok'] for r in reps)} repaired, "
              f"{sum(r['ok'] and r['scope'] == 'global' for r in reps)} global) · last: {last['stage']} · "
              f"{last['step']} · {one_line(last['line'], 100)}")
    else:
        print("Repairs so far: 0")
    actions = []
    try:
        with open(os.path.join(d, "log.txt"), encoding="utf-8") as f:
            actions = [line.rstrip() for line in f if ACTION.match(line)]
    except OSError:
        pass
    print("Last actions:")
    print("\n".join(f"  {a}" for a in actions[-10:]) or "  none")
    batches = dict(live.get("batches") or {}) if running else {}
    for path, rec in (ap.get("batches") or {}).items():
        if path not in batches and rec.get("rc") is None and rec.get("pid") and Pilot.alive(rec["pid"]):
            since = datetime.fromisoformat(rec["started"]).timestamp() if rec.get("started") else 0
            batches[path] = {"since": since, "started": {}}
    jobs = []
    for path, rec in batches.items():
        for jid, lane in batch_jobs(path):
            st = job_status(os.path.dirname(path), jid, rec.get("since", 0))
            if st and st.get("state") == "running":
                t = (rec.get("started") or {}).get(jid)
                jobs.append(f"  {jid} · {lane}" + (f" · {int(time.time() - t)} s" if t else "") + f" · {rel(path)}")
    print("Batch jobs running:")
    print("\n".join(jobs) or "  none")
    print(gpu_line())
    return 0


def watch_status(project: str) -> int:
    """`--status --watch`: the same page, live, so a detached run's countdown ticks down in another tab."""
    try:
        while True:
            page = io.StringIO()
            with contextlib.redirect_stdout(page):
                color = sys.__stdout__.isatty() and not os.environ.get("NO_COLOR")
                if color:
                    os.environ["FORCE_COLOR"] = "1"
                show_status(project)
            print("\033[H\033[2J" + page.getvalue() + "\n(Ctrl-C to leave; autopilot keeps running)", flush=True)
            time.sleep(1)
    except KeyboardInterrupt:
        return 0


PASTE = re.compile(r"^\s*<pasted_content[^>]*>\n?(.*?)\n?</pasted_content>\s*$", re.S)
MIN_PROMPT = 400           # characters: shorter saved prompts are commands ("run autopilot"), not editing prompts


def prompt_from_log(project: str, dry: bool = False) -> str | None:
    """<project>/editing-prompt.md from the newest saved prompt that is an editing prompt for this project.
    The prompt hook saves every prompt to work/prompts/<time>.md, a pasted one inside its paste wrapper."""
    pdir = os.path.join(project, "work", "prompts")
    if not os.path.isdir(pdir):
        return None
    for name in sorted(os.listdir(pdir), reverse=True):
        if not name.endswith(".md"):
            continue
        with open(os.path.join(pdir, name), encoding="utf-8", errors="replace") as f:
            text = f.read()
        m = PASTE.match(text)
        body = (m.group(1) if m else text).strip()
        if len(body) >= MIN_PROMPT and os.path.basename(os.path.normpath(project)) in body:
            out = os.path.join(project, "editing-prompt.md")
            if not dry:
                with open(out, "w", encoding="utf-8") as f:
                    f.write(body + "\n")
            print(f"autopilot: editing prompt taken from work/prompts/{name}" + (" (dry run: not written)" if dry else ""))
            return out
    return None


def ensure_scaffold(project: str, dry: bool = False) -> list[str]:
    """Create what /new-video would have made and is missing (the prompt hook may have made the folder with only
    raw/ and log.md). Never overwrites a file. Returns what was (or, dry, would be) created."""
    made = [d for d in ("raw", "assets", os.path.join("work", "logs"), "out")
            if not os.path.isdir(os.path.join(project, d))]
    log = os.path.join(project, "log.md")
    if not os.path.isfile(log):
        made.append("log.md")
    if not os.path.isfile(pst.state_path(project)):
        made.append("project-state.json")
    if dry and made:
        print(f"autopilot: would scaffold {', '.join(made)}")
    if dry or not made:
        return made
    for d in (m for m in made if m not in ("log.md", "project-state.json")):
        os.makedirs(os.path.join(project, d), exist_ok=True)
    if "log.md" in made:
        with open(log, "w", encoding="utf-8") as f:
            f.write(f"# {os.path.basename(os.path.normpath(project))} log\n\n")
    if "project-state.json" in made:
        with project_log_lock(project):
            pst.save_state(project, pst.default_state(project))
    print(f"autopilot: scaffolded {', '.join(made)}")
    return made


def running_drivers(project: str) -> list[int]:
    """PIDs of other autopilot drivers already running for this project (not this process or its parent)."""
    mine = {os.getpid(), os.getppid()}
    found = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                args = [a.decode(errors="replace") for a in f.read().split(b"\0") if a]
        except OSError:
            continue
        if int(pid) in mine or len(args) < 3 or not os.path.basename(args[0]).startswith("python"):
            continue
        if args[1].endswith("autopilot.py") and "--status" not in args and "--dry-run" not in args \
                and os.path.normpath(args[2]).endswith(os.path.normpath(project)):
            found.append(int(pid))
    return found


def prep_runtime_error() -> str | None:
    """Probe the same launchers used by Prep, including wrappers with missing targets."""
    for cmd in (["vt-python", "-P", "-c", "import numpy, scipy, soundfile, faster_whisper, torch"],
                ["whisper-ctranslate2", "--help"]):
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return f"{cmd[0]}: {exc}"
        if result.returncode:
            detail = (result.stderr or result.stdout).strip().splitlines()
            return f"{cmd[0]}: {detail[-1] if detail else f'exit {result.returncode}'}"
    return None


def ensure_prep_runtime() -> str | None:
    error = prep_runtime_error()
    if error and os.path.isfile(os.path.expanduser("~/video-toolkit/auto-repair-prep")):
        print(f"autopilot: restoring shared Prep runtime ({error})", flush=True)
        result = subprocess.run(["bash", os.path.join(ROOT, "tools", "setup_prep_runtime.sh")])
        if result.returncode:
            return f"host repair exited {result.returncode} (initial check: {error})"
        return prep_runtime_error()
    return error


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--prompt", help="the editing prompt (default: <project>/editing-prompt.md)")
    ap.add_argument("--dry-run", action="store_true", help="print the planned steps; run nothing")
    ap.add_argument("--offline", action="store_true",
                    help="only do what needs no AI (unrun batches, Prep of waiting projects), then exit")
    ap.add_argument("--status", action="store_true", help="show the running autopilot's progress (read-only)")
    ap.add_argument("--watch", action="store_true", help="with --status: redraw every second until Ctrl-C")
    ap.add_argument("--detach", action="store_true",
                    help="run in its own session (survives closing the terminal or the Claude session); "
                         "output goes to <project>/work/autopilot/driver.out")
    ap.add_argument("--providers", choices=MODES, help="claude or codex only (never touches the other), or both "
                                                        "(failover); saved with the run")
    ap.add_argument("--start", choices=pv.PROVIDERS, help="with both: the provider that starts (default claude)")
    args = ap.parse_args(argv)
    project = os.path.normpath(args.project if os.path.isabs(args.project) else os.path.join(os.getcwd(), args.project))
    project = os.path.relpath(project, ROOT) if project.startswith(ROOT + os.sep) else project
    os.chdir(ROOT)
    if not os.path.isdir(project):
        sys.exit(f"autopilot: {project} not found (create it with /new-video)")
    if args.status or args.watch:
        return watch_status(project) if args.watch else show_status(project)
    prompt = args.prompt or os.path.join(project, "editing-prompt.md")
    if not args.detach:   # a detached run does this in the child
        ensure_scaffold(project, args.dry_run)
        if not args.prompt and not os.path.isfile(prompt):
            prompt = prompt_from_log(project, args.dry_run) or prompt
    if not args.dry_run:
        running = running_drivers(project)
        if running:
            sys.exit(f"autopilot: already running for {project} (pid {', '.join(map(str, running))}); "
                     f"follow it with --status")
    saved = saved_run(project).get("providers")
    mode = args.providers or saved
    if args.start and mode in pv.PROVIDERS and args.start != mode:
        sys.exit(f"autopilot: --start {args.start} does not fit a {mode}-only run (pass --providers both)")
    if args.start and not mode:
        args.providers = "both"
    elif not mode and not args.dry_run and not args.offline and sys.stdin.isatty():
        args.providers, args.start = ask_providers()
        argv = [*argv, "--providers", args.providers, *(["--start", args.start] if args.start else [])]
    if args.detach and not args.dry_run:
        out = os.path.join(project, "work", "autopilot", "driver.out")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        rest = [a for a in argv if a != "--detach"]
        with open(out, "a", encoding="utf-8") as f, open(os.devnull) as null:
            proc = subprocess.Popen([sys.executable, os.path.abspath(__file__), *rest], cwd=ROOT, stdin=null,
                                    stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        print(f"autopilot: running detached (pid {proc.pid}) for {project}\n"
              f"  follow: tail -f {out}\n  status: python3 tools/autopilot.py {project} --status\n"
              f"  It waits out usage limits and resumes by itself; re-run the same command if it ever stops.")
        return 0
    if not args.dry_run:
        if not os.environ.get("AUTOPILOT_INHIBITED") and shutil.which("systemd-inhibit"):
            env = dict(os.environ, AUTOPILOT_INHIBITED="1")
            os.execvpe("systemd-inhibit", ["systemd-inhibit", "--what=sleep:idle", "--who=video-toolkit autopilot",
                                           "--why=a video edit is running", sys.executable, os.path.abspath(__file__),
                                           *argv], env)
        if not os.environ.get("TMUX") and os.isatty(1):
            print("Tip: add --detach (or run inside tmux), so closing the terminal doesn't stop it.")
    pilot = Pilot(project, prompt if os.path.isfile(prompt) else None, args.dry_run, args.providers, args.start)
    if args.offline:
        pilot.offline_work()
        return 0
    if not args.dry_run:
        step = pilot.next_step(pilot.load())
        if step and step[1] in ("prep", "hindi-h1"):
            error = ensure_prep_runtime()
            if error:
                print(f"autopilot: shared Prep runtime unavailable: {error}\n"
                      "Restore the host environment using setup.md (Shared venv), then rerun autopilot.",
                      file=sys.stderr)
                return 1
    return pilot.run()


if __name__ == "__main__":
    sys.exit(main())
