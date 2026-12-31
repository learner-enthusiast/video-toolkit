#!/usr/bin/env python3
"""Stage 1 · Prep without Claude on a normal run (pipeline/stages.md, pipeline/voice-cleaning.md).
usage: vt-python tools/prep.py projects/<name> [--prompt <editing-prompt.md>] [--dry-run]

Phases, each skipped when its outputs are already current: script.md from the editing prompt → recording
inventory → voice preflight → batch 1 (voice cleaning, captures, CFR proxy) → the voice gate's report checks →
batch 2 (Whisper) → voice-store, transcript check, handoff table, log.md entry, project state.
Exit 0: Prep done (prints STAGE_DONE). Exit 1: a real failure (preflight, a batch, the voice gate): stop.
Exit 10: NEEDS_CLAUDE <phase>: <why>: something only Claude can decide (a free-form prompt, an unclear
recording inventory); autopilot then runs Claude's Prep session from where this stopped.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.script_beats import id_problems, parse_beats  # noqa: E402
from tools.twin import common as twin_common  # noqa: E402

NEEDS_CLAUDE, FAILED = 10, 1
MEDIA = (".mp4", ".mov", ".mkv", ".webm", ".m4a", ".wav", ".mp3", ".aac", ".flac")
HINDI_NAME = re.compile(r"hindi|(^|[_\-. ])hi([_\-. ]|$)", re.I)
ACRONYMS = {"AI", "API", "APIS", "CPU", "GPU", "RAM", "SQL", "DB", "ID", "IDS", "URL", "HTTP", "HTTPS", "TCP", "UDP",
            "DNS", "CDN", "OTP", "UI", "UX", "JSON", "JWT", "LLM", "RAG", "AWS", "GCP", "OS", "IP", "QPS", "SDK", "CLI"}
VOICE = ("--preset", "studio", "--mode", "quality")


class Stop(Exception):
    def __init__(self, code: int, phase: str, why: str):
        super().__init__(why)
        self.code, self.phase, self.why = code, phase, why


def need_claude(phase: str, why: str) -> Stop:
    return Stop(NEEDS_CLAUDE, phase, why)


def failed(phase: str, why: str) -> Stop:
    return Stop(FAILED, phase, why)


def newer(out: str, *inputs: str) -> bool:
    """out exists and is at least as new as every existing input."""
    if not os.path.exists(out):
        return False
    t = os.path.getmtime(out)
    return all(not os.path.exists(i) or os.path.getmtime(i) <= t for i in inputs)


def load_json(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_text(path: str, text: str, mode: str = "w") -> None:
    with open(path, mode, encoding="utf-8") as f:
        f.write(text)


def read_text(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=kw.pop("cwd", ROOT), text=True, capture_output=True, **kw)


# ---------------------------------------------------------------- phase 1: script.md from the editing prompt

def unescape(text: str) -> str:
    """Google-Docs markdown export: \\[ \\] \\~ \\* escapes, `# **Heading**` and trailing double spaces."""
    text = re.sub(r"\\([\[\]~*_#>`\-.!+()|])", r"\1", text)
    text = re.sub(r"^(#+)\s*\*\*(.+?)\*\*\s*$", r"\1 \2", text, flags=re.M)
    return "\n".join(line.rstrip() for line in text.splitlines()) + "\n"


def sections(text: str) -> dict[str, str]:
    """Top-level `# Name` sections, keyed by lowercased name."""
    out, name, buf = {}, "_head", []
    for line in text.splitlines():
        m = re.match(r"^#\s+(.+?)\s*$", line)
        if m:
            out[name] = "\n".join(buf)
            name, buf = m.group(1).strip().lower(), []
        else:
            buf.append(line)
    out[name] = "\n".join(buf)
    return out


def subsection(body: str, name: str) -> tuple[str, str | None]:
    """Split `## name` out of a section: (rest, the subsection's text or None)."""
    m = re.search(rf"^##\s+{name}\s*$", body, re.M | re.I)
    if not m:
        return body, None
    nxt = re.search(r"^##\s+", body[m.end():], re.M)
    end = m.end() + nxt.start() if nxt else len(body)
    return body[:m.start()] + body[end:], body[m.end():end].strip("\n")


BEAT_LINE = re.compile(r'^\s*`?\[(B\d{2,})\s*\|\s*([^|\]]+?)\s*\|\s*(HEAD|FULL|SPLIT)((?:\s*\|[^\]]*)?)\]`?\s*·\s*'
                       r'"(.*?)"\s*(.*)$')


def accent(line: str, caps: bool) -> str:
    if not caps:
        return line

    def mark(m):
        words = m.group(0)
        return words if all(w in ACRONYMS for w in words.split()) else f"**{words}**"
    # runs of 2+ letter ALL-CAPS words; skip text already inside ** **
    parts = re.split(r"(\*\*[^*]+\*\*)", line)
    return "".join(p if p.startswith("**") else re.sub(r"\b[A-Z]{2,}(?:\s+[A-Z]{2,})*\b", mark, p) for p in parts)


def glossary(spoken: list[str]) -> tuple[list[str], list[str]]:
    """Caption spellings: names and terms as the script spells them; numbers as digits."""
    names, numbers = [], []
    for line in spoken:
        plain = line.replace("**", "")
        for sent in re.split(r"(?<=[.?!])\s+", plain):
            tokens = re.findall(r"[A-Za-z][A-Za-z0-9'’\-]*|\d[\d,.]*", sent)
            run_end = -2
            for i, tok in enumerate(tokens):
                possessive = bool(re.search(r"['’]s$", tok))
                tok = re.sub(r"['’]s?$", "", tok)
                if tok[0].isdigit():
                    if tok.rstrip(".,") not in numbers:
                        numbers.append(tok.rstrip(".,"))
                    continue
                proper = tok[0].isupper() and not tok.isupper() and (i > 0 or possessive)
                code = any(c.isdigit() for c in tok) or (re.search(r"[a-z][A-Z]", tok) is not None)
                if proper or code:
                    if run_end == i - 1 and names and not code:   # "Los Angeles": one name
                        names[-1] = f"{names[-1]} {tok}"
                    elif tok not in names:
                        names.append(tok)
                    run_end = i
    return names, numbers


def convert(prompt: str) -> tuple[str, list[str], str | None, dict]:
    """Editing prompt → (script.md text, spoken lines, Hindi section text, meta). Raises Stop when unsure."""
    text = unescape(prompt)
    secs = sections(text)
    head = secs.get("_head", "")
    title = next((k for k in secs if k.startswith("build")), None)
    if title:
        head += "\n" + secs[title]
    script = secs.get("script")
    if script is None:
        raise need_claude("script", "the prompt has no `# Script` section")
    script, sources = subsection(script, "Sources")
    script, short_cut = subsection(script, "60-second cut")
    caps = re.search(r"CAPS words", head) is not None
    hook_text = hook_visual = None
    beats, spoken = [], []
    for line in script.splitlines():
        m = BEAT_LINE.match(line)
        if m:
            bid, time, state, rest_tag, said, cue = m.groups()
            if "HOOK TEXT:" in cue:      # Google-Docs form: the hook block rides on B01's line
                hm = re.match(r"(.*?)HOOK TEXT:\s*(.*?)(?:\(accent phrase:[^)]*\))?\s*HOOK VISUAL:\s*(.*)$", cue)
                if not hm:
                    raise need_claude("script", f"{bid}: HOOK TEXT without HOOK VISUAL")
                cue, hook_text, hook_visual = hm.group(1), hm.group(2).strip(), hm.group(3).strip()
            cue = cue.strip().lstrip("→").strip()
            tag_extra = " | ".join(p.strip() for p in rest_tag.split("|") if p.strip() and p.strip() != "HOOK")
            tag = f"[{bid} | {time.strip()} | {state}{' | ' + tag_extra if tag_extra else ''}]"
            spoken.append(said)
            beats.append(f"`{tag}` · \"{accent(said, caps)}\"\n→ {cue or '(the hook: see HOOK TEXT and HOOK VISUAL)'}")
            continue
        if re.match(r"^\s*HOOK TEXT:", line):
            hook_text = line.split(":", 1)[1].strip()
        elif re.match(r"^\s*HOOK VISUAL:", line):
            hook_visual = line.split(":", 1)[1].strip()
        elif re.match(r"^\s*`?\[B\d", line):
            raise need_claude("script", f"a beat line I cannot parse: {line.strip()[:90]}")
    if not beats:
        raise need_claude("script", "no beat lines in the `# Script` section")
    if hook_text is None or hook_visual is None:
        raise need_claude("script", "no HOOK TEXT / HOOK VISUAL in the script")
    src_block = None
    if sources is not None:
        m = re.search(r"```\s*\n(.*?)```", sources, re.S)
        if not m or not re.search(r"^S\d+\s+(https?://|find the source)", m.group(1), re.M):
            raise need_claude("script", "the Sources are prose, not the template's `S2  https://…` block: "
                                        "beat, use and priority for each capture need a decision")
        src_block = m.group(1).rstrip()
    brand = re.search(r"\*\*Brand:\*\*\s*(\d)", head)
    hindi_brand = re.search(r"\*\*Hindi brand:\*\*\s*(\d)", head)
    limit = re.search(r"≤\s*<?(\d:\d{2})>?", head)
    cap = re.search(r"(?:[Ss]peed-up cap|speed-up never above)\s*<?([\d.]+)x", head)
    name = re.search(r"^#\s*(?:\*\*)?Build:\s*(.+?)(?:\*\*)?\s*$", unescape(prompt), re.M)
    names, numbers = glossary(spoken)
    out = [f"# {name.group(1).strip() if name else 'Script'}", ""]
    if brand:
        out += [f"**Brand:** {brand.group(1)}" + (f" · **Hindi brand:** {hindi_brand.group(1)}" if hindi_brand else ""), ""]
    out += [f"**Target:** ≤ {limit.group(1) if limit else '2:59'} (pace ≥ 160 wpm via `tools/cut/pace.py`, speed-up never above {cap.group(1) if cap else '1.3'}x). "
            "Full notes: `editing-prompt.md`. Written by `tools/prep.py`.", "",
            "## Glossary (exact spellings for captions)", f"- {', '.join(names)}" if names else "- (none)",
            f"- Numbers as digits: {', '.join(numbers)}" if numbers else "- Numbers as digits: (none)", "",
            "## Beats", "", "`[00:00–00:05 | SPLIT | HOOK]`", f"HOOK TEXT: {hook_text}", f"HOOK VISUAL: {hook_visual}", ""]
    out += [b + "\n" for b in beats]
    if src_block:
        out += ["## Sources", "```", src_block, "```", ""]
    if short_cut:
        out += ["## 60-second cut", short_cut.strip(), ""]
    hindi = next((secs[k] for k in secs if k.startswith("hindi script") or k.startswith("script (hindi")), None)
    meta = {"brand": brand.group(1) if brand else None, "names": names, "beats": len(beats), "sources": bool(src_block),
            "hindi": bool(hindi and hindi.strip())}
    return "\n".join(out).rstrip() + "\n", spoken, hindi, meta


def check_script(md: str, spoken: list[str], prompt: str) -> None:
    beats = parse_beats(md)
    problems = id_problems([b["id"] for b in beats if b.get("id")])
    if problems:
        raise need_claude("script", "beat IDs: " + "; ".join(problems))
    flat = re.sub(r"\s+", " ", unescape(prompt).replace("**", ""))
    for line in spoken:
        if re.sub(r"\s+", " ", line.replace("**", "")) not in flat:
            raise need_claude("script", f"a spoken line is not verbatim in the prompt: {line[:80]}")


def hindi_prompt(hindi: str, brand: str | None) -> str:
    """One beat per line, as save_hindi_script.py expects."""
    body = re.sub(r"\s*`?(\[B\d{2,}\s*\|)", r"\n\1", hindi.strip()).strip()
    return (f"**Hindi brand:** {brand}\n\n" if brand else "") + "# Hindi script\n\n" + body + "\n"


# ---------------------------------------------------------------- phase 2+: recordings, gate, batches

def inventory(project: str) -> dict:
    raw = os.path.join(project, "raw")
    files = sorted(f for f in os.listdir(raw) if f.lower().endswith(MEDIA)) if os.path.isdir(raw) else []
    hi = [f for f in files if HINDI_NAME.search(os.path.splitext(f)[0])]
    en = [f for f in files if f not in hi]
    named = [f for f in en if os.path.splitext(f)[0].lower() == "english"]
    if len(en) > 1 and len(named) == 1:   # english.mp4 beside supplied clips: the clips are not recordings
        en = named
    if len(en) != 1:
        raise need_claude("inventory", f"expected one English recording in raw/, found {len(en)}: {', '.join(en) or 'none'}")
    if len(hi) > 1:
        raise need_claude("inventory", f"more than one Hindi recording in raw/: {', '.join(hi)}")
    return {"en": os.path.join(raw, en[0]), "hi": os.path.join(raw, hi[0]) if hi else None}


def recording(project: str, raw: str) -> dict:
    work = os.path.join(project, "work")
    return {"project": project, "raw": raw, "wav": os.path.join(work, "audio/cleaned/recording-01.wav"),
            "report": os.path.join(work, "audio/reports/recording-01-clean-report.json")}


def gate_problems(rec: dict) -> tuple[list[str], dict]:
    """Every Required report check of pipeline/voice-cleaning.md, plus the listening gate's rules."""
    bad, info = [], {}
    try:
        r, rs = load_json(rec["report"]), load_json(rec["wav"] + ".run-status.json")
    except (OSError, ValueError) as e:
        return [f"report or run-status missing/unparsable: {e}"], info
    same = lambda a, b: a and os.path.realpath(a) == os.path.realpath(b)  # noqa: E731
    se, dr, om = r.get("speech_enhancement") or {}, r.get("dereverberation") or {}, r.get("output_measurements") or {}
    stages = r.get("stages") or {}
    checks = [
        (r.get("status") == "succeeded", f"status {r.get('status')}"),
        (rs.get("status") == "succeeded" and rs.get("run_id") == r.get("run_id"), "run-status is not this run's success"),
        (same(r.get("input"), rec["raw"]), f"input is {r.get('input')}"),
        (same(r.get("output"), rec["wav"]), f"output is {r.get('output')}"),
        (r.get("mode") == "quality", f"mode {r.get('mode')}"),
        (stages.get("wpe") == "processed" and stages.get("deepfilternet3") == "processed", f"stages {stages}"),
        ((r.get("production_gate") or {}).get("automated_checks_passed") is True, "automated checks did not pass"),
        (dr.get("applied") is True and isinstance(dr.get("predicted_reverb_energy_db"), (int, float))
         and math.isfinite(dr["predicted_reverb_energy_db"]), "dereverberation not applied"),
        (se.get("model") == "DeepFilterNet3" and se.get("backend") and se.get("device")
         and se.get("real_time_factor") is not None, "speech enhancement fields missing"),
        (abs(r.get("duration_delta_seconds", 9)) <= 0.02, f"duration delta {r.get('duration_delta_seconds')}"),
        (abs(om.get("integrated_lufs", 0) + 16) <= 1, f"LUFS {om.get('integrated_lufs')}"),
        (om.get("true_peak_dbtp", 0) <= -1.0, f"true peak {om.get('true_peak_dbtp')}"),
        (not r.get("input_clipping_suspected") and not r.get("output_clipping_suspected"), "clipping suspected"),
    ]
    bad += [why for ok, why in checks if not ok]
    other = [w for w in r.get("warnings") or [] if "headroom" not in w]
    if other:
        bad.append("warnings other than the headroom note: " + " | ".join(other))
    tone = r.get("tone_change_db") or {}
    wild = {k: v for k, v in tone.items() if abs(v) > 6}
    if wild:
        bad.append(f"tone change past ±6 dB: {wild}")
    info = {"run_id": r.get("run_id"), "lufs": om.get("integrated_lufs"), "tp": om.get("true_peak_dbtp"),
            "delta": r.get("duration_delta_seconds"), "device": se.get("device"),
            "tone_max": max(tone.values(), key=abs) if tone else 0.0, "warnings": r.get("warnings") or []}
    return bad, info


def known_setup(raw: str) -> tuple[bool, str]:
    """Known setups row (voice-cleaning.md): H.264 video, AAC 48 kHz stereo with L = R (dual mono)."""
    p = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,sample_rate,channels",
             "-of", "json", raw])
    try:
        streams = json.loads(p.stdout)["streams"]
    except (ValueError, KeyError):
        return False, "ffprobe failed"
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), {})
    if v.get("codec_name") != "h264" or a.get("codec_name") != "aac" or a.get("sample_rate") != "48000" \
            or a.get("channels") != 2:
        return False, f"video {v.get('codec_name')}, audio {a.get('codec_name')} {a.get('sample_rate')} Hz {a.get('channels')} ch"
    d = run(["ffmpeg", "-hide_banner", "-nostats", "-t", "120", "-i", raw, "-af", "pan=mono|c0=c0-c1,volumedetect",
             "-f", "null", "-"])
    m = re.search(r"max_volume:\s*(-?[\d.]+|-inf) dB", d.stderr)
    diff = float("-inf") if m and m.group(1) == "-inf" else float(m.group(1)) if m else 0.0
    if diff > -60:
        return False, f"L−R peak {diff:.0f} dB (not dual mono)"
    return True, f"L−R peak {'−inf' if diff == float('-inf') else f'{diff:.0f}'} dB (L = R)"


def batch_line(jid: str, timeout: int, out: str, lane: str, cmd: str) -> str:
    return f"{jid} | {timeout} | {out} | {lane} | {cmd}"


def run_batch(path: str, phase: str) -> None:
    p = subprocess.run(["bash", os.path.join(ROOT, "tools/jobs/batch.sh"), path], cwd=ROOT, text=True,
                       capture_output=True)
    if p.returncode != 0:
        rep = run([sys.executable, os.path.join(ROOT, "tools/job_report.py"), os.path.dirname(path)])
        raise failed(phase, f"{os.path.relpath(path, ROOT)} exit {p.returncode}\n{rep.stdout.strip()[-3000:]}")


def rel_to_work(work: str, path: str) -> str:
    return os.path.relpath(os.path.abspath(path), os.path.abspath(work))


def cache(cmd: str, rec: dict) -> bool:
    p = run([sys.executable, os.path.join(ROOT, "tools/asset_cache.py"), cmd, rec["project"], rec["raw"], rec["wav"],
             "--report", rec["report"], *VOICE])
    return p.returncode == 0


# ---------------------------------------------------------------- the driver

class Prep:
    def __init__(self, project: str, prompt: str | None, dry: bool):
        self.project = os.path.relpath(os.path.abspath(project), ROOT)
        self.prompt = prompt or os.path.join(self.project, "editing-prompt.md")
        self.work = os.path.join(self.project, "work")
        self.dry = dry
        self.notes: list[str] = []       # Decisions
        self.changes: list[str] = []
        self.flags: list[str] = []

    def say(self, text: str) -> None:
        print(f"prep · {text}", flush=True)

    def p(self, *parts: str) -> str:
        return os.path.join(ROOT, *parts)

    # -- phase 1
    def script(self) -> dict:
        target = os.path.join(self.project, "script.md")
        if not os.path.isfile(self.prompt):
            if os.path.isfile(target):
                return {"brand": None}
            raise need_claude("script", f"no editing prompt at {self.prompt}")
        if newer(target, self.prompt):
            md = read_text(target)
            brand = re.search(r"\*\*Brand:\*\*\s*(\d)", md)
            self.say("script.md is current: kept")
            return {"brand": brand.group(1) if brand else None, "sources": "## Sources" in md}
        prompt = read_text(self.prompt)
        md, spoken, hindi, meta = convert(prompt)
        check_script(md, spoken, prompt)
        if self.dry:
            self.say(f"would write script.md ({meta['beats']} beats, sources: {meta['sources']})")
            return meta
        write_text(target, md)
        self.changes.append(f"`script.md` from the editing prompt ({meta['beats']} beats; spoken lines verbatim; "
                            f"glossary derived from the script: {', '.join(meta['names']) or 'none'})")
        if hindi and hindi.strip():
            clean = os.path.join(self.work, "hindi-prompt.md")
            os.makedirs(self.work, exist_ok=True)
            write_text(clean, hindi_prompt(hindi, meta.get("brand")))
            for cmd in (["tools/twin/new_twin.py", self.project],
                        ["tools/twin/save_hindi_script.py", self.project, clean]):
                r = run([sys.executable, *cmd])
                if r.returncode not in (0,):
                    raise need_claude("script", f"{cmd[0]} exit {r.returncode}: {(r.stderr or r.stdout).strip()[-300:]}")
            self.changes.append("Hindi twin created and its script saved (`work/hindi-prompt.md`)")
        return meta

    # -- phases 2–7
    def go(self) -> int:
        meta = self.script()
        inv = inventory(self.project)
        twin = twin_common.twin_path(self.project)
        recs = {"EN": recording(self.project, inv["en"])}
        if inv["hi"]:
            if not os.path.isdir(twin) and not (self.dry and meta.get("hindi")):
                raise need_claude("inventory", f"a Hindi recording ({inv['hi']}) but no twin project and no Hindi script")
            recs["HI"] = recording(twin, inv["hi"])
        self.say("recordings: " + ", ".join(f"{k} {v['raw']}" for k, v in recs.items()))
        try:
            pre = run(["vt-python", "-P", self.p("tools/voice_preflight.py")])
        except OSError as exc:
            raise failed("preflight", f"cannot launch vt-python: {exc}") from exc
        if pre.returncode != 0:
            details = [l for l in pre.stdout.splitlines() if "FAIL" in l or "fix:" in l]
            raise failed("preflight", "\n".join(details) or pre.stderr.strip() or f"exit {pre.returncode}")
        self.batch1(recs, meta)
        if self.dry:
            self.say("then: the voice gate's report checks, batch 2 (Whisper), voice-store, handoff")
            return 0
        for lang, rec in recs.items():
            bad, info = gate_problems(rec)
            if bad:
                raise failed("gate", f"FAIL {lang} recording-01: " + "; ".join(bad))
            rec["info"] = info
            rec["setup"] = known_setup(rec["raw"])
            if not rec["setup"][0]:
                self.flags.append(f"- Prep · {lang} recording is a new setup ({rec['setup'][1]}): listen later, "
                                  f"`{rec['raw']}` vs `{rec['wav']}`")
        self.batch2(recs)
        return self.close(recs)

    def batch1(self, recs: dict, meta: dict) -> None:
        jobs, w = [], self.work
        en_clean = None
        for lang, rec in recs.items():
            if cache("voice-lookup", rec) and not gate_problems(rec)[0]:
                self.notes.append(f"{lang} cleaned WAV reused (voice cache hit)")
                continue
            for d in ("audio/cleaned", "audio/reports"):
                os.makedirs(os.path.join(rec["project"], "work", d), exist_ok=True)
            jid = f"0{len(jobs) + 1}-clean-{lang.lower()}"
            env = "env PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True "
            tk = os.path.relpath(ROOT, w)  # toolkit root from work/ (series projects sit one level deeper)
            cmd = (f"{env}{tk}/tools/jobs/gpu_or_cpu.sh gpu-run vt-python -P {tk}/tools/clean_audio.py "
                   f"{rel_to_work(w, rec['raw'])} {rel_to_work(w, rec['wav'])} {' '.join(VOICE)} "
                   f"--report {rel_to_work(w, rec['report'])}")
            jobs.append(batch_line(jid, 3600, rel_to_work(w, rec["wav"]), "gpu" + (f",after={en_clean}" if en_clean else ""), cmd))
            en_clean = en_clean or jid
        script_md = os.path.join(self.project, "script.md")
        if meta.get("sources") and not newer(os.path.join(w, "captures.json"), script_md):
            brand = meta.get("brand")
            dark = brand and "dark" in read_text(self.p("brands", f"brand-{brand}.md")).splitlines()[0].lower()
            jobs.append(batch_line(f"0{len(jobs) + 1}-capture", 1800, "captures/manifest.json", "net",
                                   f"node {os.path.relpath(ROOT, w)}/tools/capture_sources.mjs .." + (" --color-scheme dark" if dark else "")
                                   + (" --force" if os.path.exists(os.path.join(w, "captures/manifest.json")) else "")))
        proxy = os.path.join(w, "clips/talking_30.mp4")
        if not newer(proxy, recs["EN"]["raw"]):
            os.makedirs(os.path.dirname(proxy), exist_ok=True)
            jobs.append(batch_line(f"0{len(jobs) + 1}-cfr-en", 1800, "clips/talking_30.mp4",
                                   "enc" + (f",after={en_clean}" if en_clean else ""),
                                   f"gpu-run ffmpeg -hide_banner -y -i {rel_to_work(w, recs['EN']['raw'])} -an -vf fps=30 "
                                   "-c:v h264_nvenc -preset p5 -rc vbr -cq 18 -b:v 0 -pix_fmt yuv420p clips/talking_30.mp4"))
        self.write_and_run("prep.batch", "# Prep batch 1 (tools/prep.py): voice cleaning, web captures, CFR proxy. "
                           "Runs from work/.\n# python -P: tools/inspect/ would otherwise shadow stdlib `inspect`.", jobs, "batch 1")

    def batch2(self, recs: dict) -> None:
        w, jobs = self.work, []
        names = self.glossary_names()
        vocab = ", ".join(names + ["Bye bye, sayonara!"])
        filler = "Umm, so, uh, so so, I mean, like, um" + (f", {names[0]}, uh, {names[-1]}." if names else ".")
        base = "--compute_type int8_float16 --word_timestamps True --best_of 1 --condition_on_previous_text False"
        tk = os.path.relpath(ROOT, w)
        tool = f"env PYTHONSAFEPATH=1 {tk}/tools/jobs/gpu_or_cpu.sh gpu-run vt-python {tk}/tools/captions/transcribe.py"
        en = recs["EN"]
        for tag, extra, prompt in (("A", "", vocab), ("B", " --vad_filter True", vocab), ("C", "", filler)):
            out = f"transcripts/recording-01/{tag}/recording-01.json"
            if newer(os.path.join(w, out), en["wav"]):
                continue
            after = f",after={jobs[-1].split(' |')[0]}" if jobs else ""
            jobs.append(batch_line(f"0{len(jobs) + 1}-whisper-en-{tag.lower()}", 2400, out, "gpu" + after,
                                   f"{tool} .. {rel_to_work(w, en['wav'])} --out-dir transcripts/recording-01/{tag} -- "
                                   f"{base} --language en{extra} --initial_prompt \"{prompt}\""))
        if "HI" in recs:
            hi = recs["HI"]
            tw = rel_to_work(w, hi["project"])
            for name, extra in (("source", ""), ("source_vad", " --vad_filter True")):
                out = os.path.join(tw, f"work/transcript/hi/{name}/recording-01.json")
                if newer(os.path.join(w, out), hi["wav"]):
                    continue
                after = f",after={jobs[-1].split(' |')[0]}" if jobs else ""
                jobs.append(batch_line(f"0{len(jobs) + 1}-whisper-hi-{'a' if name == 'source' else 'b'}", 2400, out,
                                       "gpu" + after, f"{tool} {tw} {rel_to_work(w, hi['wav'])} --out-dir "
                                       f"{tw}/work/transcript/hi/{name} --language hi -- {base}{extra}"))
        self.write_and_run("prep-whisper.batch", "# Prep batch 2 (tools/prep.py): Whisper on the gate-passed cleaned "
                           "WAVs (EN plain, VAD, disfluency; HI plain, VAD). Runs from work/.", jobs, "batch 2")

    def glossary_names(self) -> list[str]:
        md = read_text(os.path.join(self.project, "script.md"))
        m = re.search(r"^## Glossary[^\n]*\n- (.+)$", md, re.M)
        return [n.strip() for n in m.group(1).split(",") if n.strip() and n.strip() != "(none)"] if m else []

    def write_and_run(self, name: str, header: str, jobs: list[str], phase: str) -> None:
        if not jobs:
            self.say(f"{phase}: every output is current")
            return
        path = os.path.join(self.work, "jobs", name)
        if self.dry:
            self.say(f"would run {phase} ({len(jobs)} jobs):\n  " + "\n  ".join(j.split(" | ")[0] for j in jobs))
            return
        os.makedirs(os.path.dirname(path), exist_ok=True)
        write_text(path, header + "\n" + "\n".join(jobs) + "\n")
        self.say(f"{phase}: {len(jobs)} jobs ({', '.join(j.split(' | ')[0] for j in jobs)})")
        run_batch(path, phase)
        self.changes.append(f"ran `work/jobs/{name}` ({len(jobs)} jobs)")

    def transcript_check(self) -> tuple[str, list[dict]]:
        tr = os.path.join(self.work, "transcripts/recording-01/A/recording-01.json")
        out = os.path.join(self.work, "logs/prep-script-match.json")
        run([sys.executable, self.p("tools/qa/script_match.py"), os.path.join(self.project, "script.md"), tr,
             "--limit", "100000", "--json", out])
        try:
            rep = load_json(out)
        except (OSError, ValueError):
            return "script match did not run", []
        weak = [l for l in rep["lines"] if l["score"] < 0.8]
        return f"script match of the raw take (retakes included): overall {rep['overall']}", weak

    def speech_span(self) -> str:
        try:
            segs = load_json(os.path.join(self.work, "transcripts/recording-01/A/recording-01.json"))["segments"]
            return f"{segs[0]['start']:.1f}–{segs[-1]['end']:.1f} s"
        except (OSError, ValueError, KeyError, IndexError):
            return "?"

    def close(self, recs: dict) -> int:
        if self.dry:
            self.say("would voice-store, check transcripts and write the handoff")
            return 0
        for rec in recs.values():
            if not cache("voice-store", rec):
                self.notes.append(f"voice-store refused {rec['wav']} (the gate passed; check asset_cache)")
        match, weak = self.transcript_check()
        rows = []
        for lang, rec in recs.items():
            i = rec["info"]
            tr = ("`work/transcripts/recording-01/{A,B,C}/recording-01.json`" if lang == "EN" else
                  f"`{rel_to_work(self.project, rec['project'])}/work/transcript/hi/{{source,source_vad}}/recording-01.json`")
            rows.append(f"| recording-01 ({lang}) | `{os.path.relpath(rec['raw'], self.project)}` → "
                        f"`{os.path.relpath(rec['wav'], self.project)}`, `{os.path.relpath(rec['report'], self.project)}` | "
                        f"{i['run_id']} | WPE, DFN3 processed, {i['device']} | {i['lufs']} / {i['tp']} / {i['delta']} | "
                        f"{i['tone_max']:+.1f} dB | {tr} |")
        setups = "; ".join(f"{k}: {'known setup' if r['setup'][0] else 'NEW setup, flagged'} ({r['setup'][1]})"
                           for k, r in recs.items())
        cpu = os.path.join(self.work, "logs/cpu-fallback.log")
        weak_txt = "; ".join(f"{l['beat']} ({l['score']})" for l in weak[:20]) or "none"
        captures = self.captures_line()
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        entry = [
            "", f"## {now} IST · Prep by tools/prep.py (no Claude session)", "",
            "**Changes**", *[f"- {c}" for c in self.changes or ["nothing new: every Prep output was current"]], "",
            f"**Decisions:** voice gate PASS on every report check (pipeline/voice-cleaning.md). {setups}. "
            + " ".join(self.notes), "",
            f"**Not done / blocked:** {'CPU fallback used: see `work/logs/cpu-fallback.log`. ' if os.path.exists(cpu) else ''}"
            "nothing else.", "",
            "### Handoff", "**Stage:** Prep (done)",
            "**Handoff:** voice gate PASS, listening: automated pass. "
            + "Warnings: " + ("; ".join(sorted({w for r in recs.values() for w in r['info']['warnings']})) or "none") + ".",
            "", "| ID (lang) | Source → cleaned WAV, report | run_id | Stages | LUFS / dBTP / Δ duration | Tone max | Transcripts |",
            "|---|---|---|---|---|---|---|", *rows, "",
            f"**For Cut (EN):** speech runs {self.speech_span()} in the source. {match}. Beats under 0.8 in the raw take "
            f"(check these by ear or decode; retakes and slips also lower it): {weak_txt}.",
            f"**For Compose:** {captures}",
            "**Next:** Stage 2 · Cut, in a new session.",
            "**Next step reads:** `pipeline/take-selection.md`, `pipeline/pace.md`, `pipeline/music.md`", ""]
        from tools.project_log_lock import project_log_lock
        with project_log_lock(self.project):
            with open(os.path.join(self.project, "log.md"), "a", encoding="utf-8") as f:
                f.write("\n".join(entry))
        if self.flags:
            os.makedirs(os.path.join(self.work, "autopilot"), exist_ok=True)
            with open(os.path.join(self.work, "autopilot/flags.md"), "a", encoding="utf-8") as f:
                f.write("\n".join(self.flags) + "\n")
        for cmd in (["set-stage", self.project, "prep"], ["sync-handoff", self.project]):
            run([sys.executable, self.p("tools/project_state.py"), *cmd])
        print("STAGE_DONE")
        return 0

    def captures_line(self) -> str:
        path = os.path.join(self.work, "captures/manifest.json")
        if not os.path.exists(path):
            return "no web captures (the script has no Sources)."
        srcs = [s for s in load_json(path).get("sources", []) if s.get("use") != "context"]
        ok = [s["id"] + (" (archived copy)" if s.get("archived") else "") for s in srcs if s.get("status") == "ok"]
        bad = [f"{s['id']} {s.get('status')} ({s.get('reason')})" for s in srcs if s.get("status") != "ok"]
        return (f"captures {len(ok)}/{len(srcs)} ok: {', '.join(ok) or 'none'}"
                + (f"; not captured: {'; '.join(bad)} (handle per pipeline/web-capture.md)" if bad else "") + ".")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project")
    ap.add_argument("--prompt")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    project = os.path.abspath(a.project)
    prompt = os.path.abspath(a.prompt) if a.prompt else None
    os.chdir(ROOT)   # every path below is toolkit-root relative
    if not os.path.isfile(os.path.join(project, "log.md")):
        print(f"FAIL setup: {a.project} is not a project (no log.md)")
        return FAILED
    try:
        return Prep(project, prompt, a.dry_run).go()
    except Stop as s:
        print(f"{'NEEDS_CLAUDE' if s.code == NEEDS_CLAUDE else 'FAIL'} {s.phase}: {s.why}")
        return s.code


if __name__ == "__main__":
    sys.exit(main())
