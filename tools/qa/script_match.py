#!/usr/bin/env python3
"""Rough-cut gate: does the cut say every script line? (pipeline/autopilot.md, Gates)

usage: vt-python tools/qa/script_match.py <script.md> <cut transcript> [--media roughcut.mp4 | --duration S]
                                          [--limit 179] [--json out.json]
The transcript is a Whisper JSON (segments/words), a word list ([{word|text, start}]) or plain text.
Both sides are normalised (case, punctuation, hyphens, digits → words) and compared line by line,
in order. PASS (exit 0) only when all hold: overall match ≥ 0.90, every script line ≥ 0.80, length
< --limit seconds, no flagged retakes (a run of ≥ 4 extra words that repeats a script line).
Hindi number words count as numbers ("gyara" = eleven); --romanized (twin) also folds spellings on both sides.
Prints one line; FAIL (exit 1) names each failed check. Exit 2: bad input.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from difflib import SequenceMatcher

if __package__ in (None, ""):
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from tools.script_marks import spoken_beats  # noqa: E402

OVERALL_MIN = 0.90
LINE_MIN = 0.80
RETAKE_WORDS = 4

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
        "sixteen seventeen eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
SCALES = ((10**12, "trillion"), (10**9, "billion"), (10**6, "million"), (1000, "thousand"), (100, "hundred"))
ORDINAL = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth",
           "nine": "ninth", "twelve": "twelfth"}


def int_words(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    for size, name in SCALES:
        if n >= size:
            head, rest = divmod(n, size)
            return f"{int_words(head)} {name}" + (f" {int_words(rest)}" if rest else "")
    return str(n)


def ordinal_words(n: int) -> str:
    words = int_words(n).split()
    last = words[-1]
    if last in ORDINAL:
        words[-1] = ORDINAL[last]
    elif last.endswith("y"):
        words[-1] = last[:-1] + "ieth"
    else:
        words[-1] = last + "th"
    return " ".join(words)


NUMBER = re.compile(r"(?<![\w.])(\d[\d,]*)(?:\.(\d+))?(st|nd|rd|th)?(%?)")


def _number(m: re.Match) -> str:
    whole = int(m.group(1).replace(",", ""))
    if m.group(3):
        out = ordinal_words(whole)
    else:
        out = int_words(whole)
        if m.group(2):
            out += " point " + " ".join(ONES[int(d)] for d in m.group(2))
    return f" {out}{' percent' if m.group(4) else ''} "


VALUE = {w: i for i, w in enumerate(ONES)} | {w: 10 * i for i, w in enumerate(TENS) if w != "_"}
SCALE = {name: size for size, name in SCALES}
# A Hindi twin's romanized transcript reads numbers in Hindi ("raat ke gyara baje" for "eleven"). Only spellings no
# English line uses: never "do" (2), "teen" (3), "bees" (20), "tees" (30).
HINDI_NUMBERS = {
    "ek": "one", "chaar": "four", "char": "four", "paanch": "five", "panch": "five", "chhe": "six", "chhah": "six",
    "saat": "seven", "aath": "eight", "aat": "eight", "nau": "nine", "das": "ten",
    **dict.fromkeys(("gyarah", "gyara", "gyaarah", "gyaara", "igyarah"), "eleven"),
    **dict.fromkeys(("barah", "bara", "baarah", "baara"), "twelve"),
    **dict.fromkeys(("terah", "tera", "teraah"), "thirteen"),
    **dict.fromkeys(("chaudah", "chauda", "choudah"), "fourteen"),
    **dict.fromkeys(("pandrah", "pandra", "pandhrah"), "fifteen"),
    **dict.fromkeys(("solah", "sola"), "sixteen"),
    **dict.fromkeys(("satrah", "satra", "sattrah"), "seventeen"),
    **dict.fromkeys(("atharah", "athara", "attharah"), "eighteen"),
    **dict.fromkeys(("unnis", "unees", "unnees"), "nineteen"),
    "chaalis": "forty", "chalis": "forty", "pachaas": "fifty", "pachas": "fifty", "saath": "sixty",
    "sattar": "seventy", "assi": "eighty", "nabbe": "ninety", "sau": "hundred", "hazaar": "thousand", "hazar": "thousand",
}


def _chunks(run: list[str]) -> list[int]:
    """Spoken pieces without a scale word: "twenty sixteen" -> [20, 16], "two fifty six" -> [2, 56]."""
    out, i = [], 0
    while i < len(run):
        v = VALUE[run[i]]
        if 20 <= v < 100 and v % 10 == 0 and i + 1 < len(run) and 0 < VALUE.get(run[i + 1], 0) < 10:
            v, i = v + VALUE[run[i + 1]], i + 1
        out.append(v)
        i += 1
    return out


def _digits(run: list[str]) -> str:
    """A run of number words as one digit string, however it was read: "two thousand sixteen", "twenty sixteen"
    and "2016" all become 2016; "twenty five thousand five hundred nineteen" (Curve25519) becomes 25519."""
    words = [w for w in run if w != "and"]
    if any(w in SCALE for w in words):
        total = part = 0
        for w in words:
            if w in SCALE:
                if SCALE[w] == 100:
                    part = (part or 1) * 100
                else:
                    total, part = total + (part or 1) * SCALE[w], 0
            else:
                part += VALUE[w]
        return str(total + part)
    first, *rest = _chunks(words)
    return str(first) + "".join(f"{c:02d}" if c >= 10 or first >= 10 else str(c) for c in rest)   # 19|84, 2|56, 1|2|3


def _collapse(tokens: list[str]) -> list[str]:
    out, run = [], []
    for k, w in enumerate(tokens + [""]):
        in_run = w in VALUE or w in SCALE or (
            w == "and" and run and run[-1] in SCALE and k + 1 < len(tokens) and tokens[k + 1] in VALUE)
        if in_run:
            run.append(w)
            continue
        if run:
            out.append(_digits(run))
            run = []
        if w:
            out.append(w)
    return out


ROMANIZED = False   # --romanized: a Hindi twin's transcript, spelt however the romanizer heard it


def fold(word: str) -> str:
    """One spelling for a romanized word: "lokal"/"local", "saayonaara"/"sayonara", "chhupa"/"chupa"."""
    word = re.sub(r"(?<=[bcdfgjklmnpqrstvwxz])h", "", word)
    for a, b in (("c", "k"), ("q", "k"), ("z", "j"), ("w", "v"), ("y", "i"), ("ee", "i"), ("oo", "u"), ("aa", "a")):
        word = word.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", word)


def normalise(text: str) -> list[str]:
    """Words for matching. Numbers become digit strings on both sides, whichever way they were written or heard."""
    text = text.lower().replace("’", "'")
    text = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])(?!(?:st|nd|rd|th)\b)", " ", text)   # curve25519, 5g
    text = NUMBER.sub(_number, text)
    text = re.sub(r"[-–—/_]", " ", text)
    text = re.sub(r"'", "", text)
    text = re.sub(r"[^\w\s]", " ", text)
    words = _collapse([HINDI_NUMBERS.get(w, w) for w in text.split()])
    return [fold(w) for w in words] if ROMANIZED else words


def script_lines(script_text: str) -> list[tuple[str, str]]:
    """[(beat, sentence)] of the spoken script, in order."""
    lines = []
    for beat, said in spoken_beats(script_text):
        for sentence in re.split(r"(?<=[.?!])\s+", said):
            if normalise(sentence):
                lines.append((beat or "?", sentence.strip()))
    return lines


def load_transcript(path: str) -> tuple[list[str], list[float | None]]:
    """(raw words, start times or None) from Whisper JSON, a word list or plain text."""
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return raw.split(), [None] * len(raw.split())
    items = []
    if isinstance(data, dict) and data.get("segments"):
        for seg in data["segments"]:
            if seg.get("words"):
                items += seg["words"]
            else:
                items.append({"word": seg.get("text", ""), "start": seg.get("start")})
    elif isinstance(data, dict) and isinstance(data.get("words"), list):
        items = data["words"]
    elif isinstance(data, list):
        items = data
    elif isinstance(data, dict) and data.get("text"):
        return data["text"].split(), [None] * len(data["text"].split())
    words, starts = [], []
    for it in items:
        text = it if isinstance(it, str) else (it.get("word") or it.get("text") or "")
        start = None if isinstance(it, str) else it.get("start")
        # Whisper splits "71.3" into " 71" + ".3": a piece without a leading space joins the last word.
        if words and text and not text[0].isspace() and text[0] in ".,%":
            words[-1] += text.split()[0]
            text = " ".join(text.split()[1:])
        for w in text.split():
            words.append(w)
            starts.append(start)
    return words, starts


def media_seconds(path: str) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def ratio(a: list[str], b: list[str]) -> float:
    if not a and not b:
        return 1.0
    return SequenceMatcher(None, " ".join(a), " ".join(b), autojunk=False).ratio()


def best_window(line: list[str], toks: list[str], lo: int, hi: int) -> tuple[float, int, int]:
    """Best fuzzy match of `line` in toks[lo:hi] over windows of about its length."""
    n = len(line)
    best = (0.0, lo, lo)
    sizes = sorted({max(1, n + d) for d in range(-max(1, n // 4), max(1, n // 2) + 1)})
    for size in sizes:
        for i in range(max(0, lo), max(lo, min(hi, len(toks)) - size) + 1):
            r = ratio(line, toks[i:i + size])
            if r > best[0]:
                best = (r, i, i + size)
    return best


def match(lines: list[tuple[str, str]], words: list[str]) -> dict:
    toks, owner = [], []
    for i, w in enumerate(words):
        for t in normalise(w):
            toks.append(t)
            owner.append(i)
    script_toks, line_of = [], []
    norm_lines = [normalise(text) for _, text in lines]
    for k, nl in enumerate(norm_lines):
        script_toks += nl
        line_of += [k] * len(nl)
    sm = SequenceMatcher(None, script_toks, toks, autojunk=False)
    pos = {}
    for a, b, size in sm.get_matching_blocks():
        for j in range(size):
            pos[a + j] = b + j
    results, used = [], set()
    start = 0
    cursor = 0
    for k, nl in enumerate(norm_lines):
        idx = range(start, start + len(nl))
        start += len(nl)
        hits = [pos[i] for i in idx if i in pos]
        if hits:
            lo, hi = min(hits), max(hits) + 1
            pad = max(3, len(nl) // 4)   # a short line whose first words were misheard ("search hyper lokal hai")
            score, s, e = best_window(nl, toks, max(cursor, lo - pad), hi + pad)
        else:
            score, s, e = best_window(nl, toks, cursor, cursor + 3 * len(nl) + 20)
        if score >= 0.5:  # a weak line still owns its words: they are not a retake
            cursor = e
            used.update(range(s, e))
        results.append({"beat": lines[k][0], "line": lines[k][1], "score": round(score, 3),
                        "heard": " ".join(toks[s:e])})
    # Extra runs of words that repeat a script line: a retake left in the cut.
    retakes, run = [], []
    for j in range(len(toks) + 1):
        if j < len(toks) and j not in used:
            run.append(j)
            continue
        if len(run) >= RETAKE_WORDS:
            seg = [toks[i] for i in run]
            for k, nl in enumerate(norm_lines):
                if (len(nl) >= RETAKE_WORDS and results[k]["score"] >= LINE_MIN
                        and best_window(nl, seg, 0, len(seg))[0] >= LINE_MIN):
                    retakes.append({"beat": lines[k][0], "heard": " ".join(seg), "word_index": owner[run[0]]})
                    break
        run = []
    total = sum(len(nl) for nl in norm_lines) or 1
    overall = sum(r["score"] * len(nl) for r, nl in zip(results, norm_lines)) / total
    return {"overall": round(overall, 3), "lines": results, "retakes": retakes}


def fmt(seconds: float) -> str:
    return f"{int(seconds // 60)}:{seconds % 60:04.1f}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("transcript")
    ap.add_argument("--media", help="rough cut video or voice WAV (length via ffprobe)")
    ap.add_argument("--duration", type=float, help="cut length in seconds")
    ap.add_argument("--limit", type=float, default=179.0, help="length must be below this (default 2:59)")
    ap.add_argument("--json", help="write the full report here")
    ap.add_argument("--romanized", action="store_true",
                    help="Hindi twin: fold romanized spellings (lokal = local) on both sides; thresholds unchanged")
    args = ap.parse_args(argv)
    global ROMANIZED
    ROMANIZED = args.romanized
    try:
        with open(args.script, encoding="utf-8") as f:
            lines = script_lines(f.read())
        words, starts = load_transcript(args.transcript)
        seconds = args.duration if args.duration is not None else (media_seconds(args.media) if args.media else None)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"script_match: ERROR {exc}")
        return 2
    if not lines or not words:
        print("script_match: ERROR no spoken script lines" if not lines else "script_match: ERROR empty transcript")
        return 2
    report = match(lines, words)
    for r in report["retakes"]:
        t = starts[r["word_index"]] if r["word_index"] < len(starts) else None
        r["at"] = None if t is None else round(float(t), 2)
    weak = [r for r in report["lines"] if r["score"] < LINE_MIN]
    fails = []
    if report["overall"] < OVERALL_MIN:
        fails.append(f"overall match {report['overall']:.2f} < {OVERALL_MIN:.2f}")
    if weak:
        fails.append(f"{len(weak)} line(s) under {LINE_MIN:.2f}: " + "; ".join(
            f"{r['beat']} \"{r['line'][:40]}\" {r['score']:.2f}" for r in weak[:3]) + (" …" if len(weak) > 3 else ""))
    if seconds is None:
        fails.append("length unknown (give --media or --duration)")
    elif seconds >= args.limit:
        fails.append(f"length {fmt(seconds)} ≥ {fmt(args.limit)}")
    if report["retakes"]:
        fails.append(f"{len(report['retakes'])} flagged retake(s): " + "; ".join(
            f"{r['beat']} @{r['at']}s" for r in report["retakes"][:3]))
    report.update({"pass": not fails, "fails": fails, "seconds": seconds, "limit": args.limit,
                   "lines_ok": len(report["lines"]) - len(weak), "lines_total": len(report["lines"])})
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
    length = fmt(seconds) if seconds is not None else "?"
    head = (f"match {report['overall']:.2f} · lines {report['lines_ok']}/{report['lines_total']} ≥ {LINE_MIN:.2f}"
            f" · {length} · retakes {len(report['retakes'])}")
    print(f"script_match: PASS {head}" if not fails else f"script_match: FAIL {head} · " + " | ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
