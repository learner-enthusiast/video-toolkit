#!/usr/bin/env python3
"""Teleprompter marks in spoken lines (templates/script-reel.md): the one parser.

  WORD      caption emphasis (ordinary acronyms keep their spelling)
  **word**  legacy teleprompter formatting
  /         short breath
  //        beat before a reveal or punchline -> that pause is held (CLAUDE.md, House numbers)

Only spoken text is ever changed: the quoted (or bare) words after a beat tag, or every line of a plain
text such as transcript/caption_text.md. A script with no mark at all is returned untouched, so older
scripts and their ALL-CAPS words stay as written.

usage: vt-python tools/script_marks.py <script.md>                       power words, beats, warnings (JSON)
       vt-python tools/script_marks.py <script.md> --clean               the text without marks
       vt-python tools/script_marks.py <script.md> --caption-text <out>  `### B07` sections for build_timeline.py
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Iterable, NamedTuple

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from tools.script_beats import HOOK_LINE, TAG, is_hook_tag  # noqa: E402

# CLAUDE.md -> House numbers is the source of these two; tests/test_script_marks.py checks they agree
WPM = 160
BEAT_PAUSE_S = 0.45
MAX_POWER_PER_SENTENCE = 2

# a slash is a mark only when it ends a word or stands alone: "A/B", "https://x" and "/reel" are not marks
_END = r"(?=\s|$|[\"”'’)])"
_BEAT = rf"(?<![:/])//{_END}|(?<!\S)//(?=\S)"
_BREATH = rf"(?<![:/])/{_END}"
_PIECE = re.compile(rf"(?P<beat>{_BEAT})|(?P<breath>{_BREATH})|(?P<bold>\*\*)|(?P<word>[^\W_]+(?:['’\-.,][^\W_]+)*)")
_SLASHES = re.compile(rf"[ \t]*(?:{_BEAT}|{_BREATH})[ \t]*")
_ANY_MARK = re.compile(rf"{_BEAT}|{_BREATH}|\*\*[^*\n]+\*\*")
# `**Brand:** 1`, `**End card** (...)`: script metadata, not a spoken line that starts with a power word
_META = re.compile(r"^\*\*[^*]*:\*\*|^\*\*[^*]+\*\*\s*(?:\(|→|$)")
_STOP = re.compile(r"^#{1,3}\s+(?:(?:Hindi\s+)?(?:60-second cut|trailer)\b|Hindi script\b)", re.I)
_QUOTED = re.compile(r'"([^"]*)"|“([^”]*)”')
_UNIT = re.compile(r"[\d.,]+(?:[KMBGTX]|MS|GB|MB|KB|TB)")  # 1M, 10K, 5G, 400MS: a number with its unit

ACRONYMS = frozenset("""
AI API APIS ASR ATM AWS CEO CI CD CLI CORS CPU CSRF CSS CSV CTO CDN DB DFS BFS DNS DOM DP DSA EMI ETA EU
FAQ FIFO GB GPS GPT GPU GST H3 HMAC HR HTML HTTP HTTPS ID IDE IP IPL IST JSON JWKS JWT KB KV KYC LLM LRU
MB MCP MCU ML MMR MS OIDC OK OOM OS OTP PAN PDF PR QA QPS QR RAG RAM REST RPC RPM RPS S2 SDK SFU SLA SMS SQL SSE SSH
SSL SSO TB TCP TLE TLS TPM TTFT TTL TV UI UK UPI URL USA USD INR UUID UX VM XSS YAML
""".split())


class Span(NamedTuple):
    beat: str | None
    start: int      # character offsets in the whole text
    end: int
    line: int       # 1-based
    first: bool     # in the main script (before a short-cut or Hindi section)


def _blank_comments(text: str) -> str:
    """HTML comments as spaces, so offsets and line numbers stay."""
    return re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m[0]), text, flags=re.S)


def spoken_spans(text: str) -> list[Span]:
    """Where the spoken words are. With beat tags: after the last tag on a line, up to `→`; the quoted parts
    if there are any, else the rest; untagged lines continue a beat up to a blank line, heading or list.
    Without tags (caption_text.md): every line that isn't a heading or metadata."""
    visible = _blank_comments(text)
    tagged = any(not is_hook_tag(m) for m in TAG.finditer(visible))
    spans: list[Span] = []
    offset, beat, open_beat, main = 0, None, False, True
    for number, full in enumerate(visible.split("\n"), 1):
        start_of_line, offset = offset, offset + len(full) + 1
        line = full.rstrip("\r")
        stripped = line.strip()
        if _STOP.match(stripped) and spans:
            main = False
        body = 0
        if HOOK_LINE.match(line) or any(is_hook_tag(m) for m in TAG.finditer(line)):
            open_beat = False
            continue
        if tagged:
            tags = list(TAG.finditer(line))
            if tags:
                beat, body, open_beat = tags[-1]["id"], tags[-1].end(), True
            elif not stripped or stripped.startswith(("#", "|", "- ", ">", "```")) or _META.match(stripped):
                open_beat = False
                continue
            elif not open_beat:
                continue
        else:
            heading = re.match(r"^###\s+(\S+)", stripped)
            if heading:
                beat = heading[1]
            if not stripped or stripped.startswith(("#", "|", "```")) or _META.match(stripped):
                continue
        stop = line.find("→", body)
        stop = len(line) if stop < 0 else stop
        chunk = line[body:stop]
        quoted = [m for m in _QUOTED.finditer(chunk)] if tagged else []
        if quoted:
            for m in quoted:
                group = 1 if m[1] is not None else 2
                spans.append(Span(beat, start_of_line + body + m.start(group), start_of_line + body + m.end(group), number, main))
            continue
        lead = len(chunk) - len(chunk.lstrip(" \t`·-–—" if tagged else " \t"))
        rest = chunk[lead:].rstrip(" \t`")
        if rest:
            spans.append(Span(beat, start_of_line + body + lead, start_of_line + body + lead + len(rest), number, main))
    return spans


def has_marks(text: str, spans: list[Span] | None = None) -> bool:
    spans = spoken_spans(text) if spans is None else spans
    return any(_ANY_MARK.search(text[s.start:s.end]) for s in spans)


def strip_marks(piece: str) -> str:
    """Marks out of one short string (a cue anchor, a phrase). No casing changes."""
    if not _ANY_MARK.search(piece):
        return piece
    text = piece.replace("**", "")

    def gap(m: re.Match) -> str:
        """a mark leaves one space between words, and none next to a quote or at either end"""
        before, after = text[:m.start()][-1:], text[m.end():m.end() + 1]
        return "" if before in ("", '"', "“", "(") or after in ("", '"', "”", ")") else " "

    return re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", _SLASHES.sub(gap, text))


# ---------- casing

def _glossary_terms(text: str) -> list[str]:
    section = re.search(r"^##\s+Glossary[^\n]*\n(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    lines = [l.strip()[2:] for l in section[1].splitlines() if l.strip().startswith("- ") and "<" not in l] if section else []
    return [w.strip(" `.;:()") for line in lines for term in line.split(",") for w in term.split()]


def _is_caps(word: str) -> bool:
    letters = [c for c in word if c.isalpha()]
    return bool(letters) and sum(c.isalnum() for c in word) >= 2 and all(c.isupper() for c in letters)


class Casing:
    """How a word is normally written: the glossary, then the rest of the script, then known acronyms."""

    def __init__(self, text: str, glossary: Iterable[str] = ()):
        self.glossary = {w.lower(): w for w in [*_glossary_terms(text), *(w for term in glossary for w in term.split())] if w}
        body = re.sub(r"^##\s+Sources\b.*?(?=^##?\s|\Z)", " ", _blank_comments(text), flags=re.M | re.S)
        body = "\n".join("" if HOOK_LINE.match(line) else line for line in body.split("\n"))
        body = re.sub(r"https?://\S+|\[[^\]\n]*\]", " . ", body)  # URLs and beat tags are not prose
        self.lower: set[str] = set()
        self.cased: dict[str, str] = {}
        for m in re.finditer(r"[^\W_]+(?:['’\-][^\W_]+)*", body):
            word = m[0]
            if _is_caps(word):
                continue
            if word == word.lower():
                self.lower.add(word)
                continue
            before = body[:m.start()].rstrip(" \t*`\"“'‘")
            starts_sentence = not before or before[-1] in ".?!:\n→·|-–—#>"
            if not starts_sentence or any(c.isupper() for c in word[1:]):  # a first letter alone proves nothing there
                self.cased.setdefault(word.lower(), word)

    def restore(self, word: str, sentence_start: bool) -> tuple[str, bool]:
        """(the word as normally written, True if that's known rather than guessed)."""
        possessive = re.fullmatch(r"(.+?)(['’])S", word)
        if possessive:
            stem, sure = self.restore(possessive[1], sentence_start)
            return f"{stem}{possessive[2]}s", sure
        key = word.lower()
        if re.fullmatch(r"I(['’](M|VE|LL|D))?", word):
            return "I" + key[1:], True
        if key in self.glossary:
            return self.glossary[key], True
        if key in self.lower:
            return (key[0].upper() + key[1:] if sentence_start else key), True
        if key in self.cased:
            return self.cased[key], True
        if word in ACRONYMS or _UNIT.fullmatch(word):
            return word, True
        if word.endswith("S") and word[:-1] in ACRONYMS:
            return word[:-1] + "s", True
        if "-" in word:
            parts = [self.restore(p, sentence_start and i == 0) if _is_caps(p) else (p.lower(), True) for i, p in enumerate(word.split("-"))]
            return "-".join(p for p, _ in parts), all(sure for _, sure in parts)
        letters = [c for c in word if c.isalpha()]
        if len(letters) >= 2 and not any(c in "AEIOUY" for c in letters):
            return word, True   # no vowel: an acronym (CDN, HTTP), not a shouted word
        guess = key[0].upper() + key[1:] if sentence_start else key
        return guess, False


# ---------- one parsed script

class Parsed(NamedTuple):
    text: str                      # the whole text with spoken spans cleaned
    beats: list[dict]              # [{beat, words: [clean tokens], raw: str}] main script only, in order
    power: list[dict]              # [{beat, word, index}] index = token position in the beat
    pauses: list[dict]             # [{beat, after, index, at}] at = tokens in the whole script before the //
    warnings: list[str]


def _tokens(text: str) -> list[str]:
    return [t for t in text.replace("...", " ").replace("…", " ").split() if re.search(r"[^\W_]", t)]


def parse(text: str, glossary: Iterable[str] = (), *, caps_only: bool = False) -> Parsed:
    spans = spoken_spans(text)
    marked = caps_only or has_marks(text, spans)
    casing = Casing(text, glossary) if marked else None
    pieces: list[tuple[int, int, str]] = []
    beats: list[dict] = []
    power: list[dict] = []
    pauses: list[dict] = []
    warnings: list[str] = []
    total, previous_beat, sentence_start, in_sentence, last_line = 0, object(), True, 0, 0
    for span in spans:
        raw = text[span.start:span.end]
        if span.beat != previous_beat:
            previous_beat, sentence_start, in_sentence = span.beat, True, 0
            if span.first:
                beats.append({"beat": span.beat, "words": [], "raw": ""})
        current = beats[-1] if span.first and beats else None
        out, last, bold, found, stops = [], 0, False, [], []
        if marked:
            for m in _PIECE.finditer(raw):
                gap = raw[last:m.start()]
                if re.search(r"[.?!]", gap):
                    sentence_start = True
                out.append(gap)
                last = m.end()
                built = "".join(out)
                if m["bold"]:
                    bold = not bold
                elif m["beat"] or m["breath"]:
                    if m["beat"]:
                        stops.append(len(built))
                    out.append(m[0])  # taken out below, with the spaces around it
                else:
                    word, shouted = m["word"], _is_caps(m["word"])
                    emphasised = bold and not caps_only
                    if shouted:
                        restored, sure = casing.restore(word, sentence_start)
                        if restored != word:
                            emphasised = True
                            if not sure:
                                warnings.append(f"line {span.line}: casing of {word!r} is a guess -> {restored!r}")
                        word = restored
                    if emphasised:
                        found.append(len(built))
                    out.append(word)
                    sentence_start = False
            out.append(raw[last:])
            if raw.count("**") % 2:
                warnings.append(f"line {span.line}: unpaired ** in a spoken line")
        else:
            out = [raw]
        recased = "".join(out)
        cleaned = strip_marks(recased)
        if cleaned != raw:
            pieces.append((span.start, span.end, cleaned))
        if current is None:
            continue

        def position(at: int) -> int:
            """index of the cleaned span's token that character `at` of the re-cased span belongs to"""
            prefix = strip_marks(recased[:at]) if recased[:at].strip() else ""
            joined = at > 0 and not recased[at - 1].isspace() and bool(_tokens(prefix[-1:] and prefix.split()[-1]))
            return len(_tokens(prefix)) - joined

        base = len(current["words"])
        words = _tokens(cleaned)
        for at in found:
            index = position(at)
            if index < len(words) and not any(p["beat"] == span.beat and p["index"] == base + index for p in power):
                power.append({"beat": span.beat, "word": words[index].strip(".,?!:;\"'“”‘’()"), "index": base + index, "line": span.line})
        for at in stops:
            index = position(at)
            before = words[index - 1] if index else (current["words"][-1] if current["words"] else None)
            if before is None:
                before = next((b["words"][-1] for b in reversed(beats[:-1]) if b["words"]), None)
            pauses.append({"beat": span.beat, "after": before.strip(".,?!:;\"'“”‘’()") if before else None,
                           "index": base + index, "at": total + index})
        current["words"] += words
        current["raw"] = f"{current['raw']} {raw.strip()}".strip()
        total += len(words)
    # the two-per-sentence limit (scriptwriting, Delivery)
    for beat in beats:
        marks = {p["index"] for p in power if p["beat"] == beat["beat"]}
        count = 0
        for i, word in enumerate(beat["words"]):
            count += i in marks
            if re.search(r"[.?!][\"”']?$", word) or i + 1 == len(beat["words"]):
                if count > MAX_POWER_PER_SENTENCE:
                    warnings.append(f"{beat['beat'] or 'a beat'}: {count} power words in one sentence (at most {MAX_POWER_PER_SENTENCE})")
                count = 0
    for start, end, cleaned in reversed(pieces):
        text = text[:start] + cleaned + text[end:]
    return Parsed(text, beats, power, pauses, warnings)


def clean(text: str, glossary: Iterable[str] = ()) -> str:
    """The text with `/`, `//` and `**` gone and CAPS power words back in normal casing (spoken text only)."""
    return parse(text, glossary).text


def power_words(text: str, glossary: Iterable[str] = ()) -> list[dict]:
    """Power words in order: {beat, word, index (token position in the beat), line}."""
    return parse(text, glossary).power


def beats(text: str) -> list[dict]:
    """The `//` beats in order: {beat, after (the word before it), index, at}."""
    return parse(text).pauses


def spoken_beats(text: str) -> list[tuple[str | None, str]]:
    """[(beat id, cleaned spoken text)] of the main script, in order."""
    return [(b["beat"], " ".join(b["words"])) for b in parse(text).beats]


def caption_text(text: str) -> str:
    """transcript/caption_text.md from a script: one `### B07` section per beat (then edit for slips and order)."""
    sections = [(b["beat"], " ".join(b["words"])) for b in parse(text, caps_only=True).beats
                if b["beat"] and b["words"]]
    return "".join(f"### {beat}\n{said}\n\n" for beat, said in sections)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--caption-text", metavar="OUT")
    ap.add_argument("--force", action="store_true", help="replace an existing caption text (it may hold hand edits)")
    args = ap.parse_args(argv)
    with open(args.script, encoding="utf-8") as f:
        text = f.read()
    parsed = parse(text)
    for warning in parsed.warnings:
        print(f"WARN {warning}", file=sys.stderr)
    if args.clean:
        sys.stdout.write(parsed.text)
    elif args.caption_text:
        if os.path.exists(args.caption_text) and not args.force:
            print(f"{args.caption_text} exists (it may hold hand edits): use --force to replace it", file=sys.stderr)
            return 1
        content = caption_text(text)
        if not content:
            print("no spoken beats with IDs in this script", file=sys.stderr)
            return 1
        os.makedirs(os.path.dirname(args.caption_text) or ".", exist_ok=True)
        with open(args.caption_text, "w", encoding="utf-8") as f:
            f.write(content)
        print(args.caption_text)
    else:
        json.dump({"power_words": parsed.power, "beats": parsed.pauses, "warnings": parsed.warnings}, sys.stdout, indent=2, ensure_ascii=False)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
