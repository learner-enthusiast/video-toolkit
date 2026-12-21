"""Teleprompter marks: tools/script_marks.py, tools/teleprompter.py and what they feed (captions, cut, Hindi)."""
import os
import re
import tempfile
import unittest

from tests.tool_fixtures import REPO, py, read_json, speech_wav, write, write_json
from tools import script_marks as sm, teleprompter as tp
from tools.captions import hindi_text
from tools.script_beats import parse_beats

SCRIPT = '''# Reel: the trailer test

**Brand:** 1

## Glossary (exact spellings for captions)
- Uber, PostgreSQL

`[B01 | 00:00–00:03 | HEAD]` · "Click **resend** three times / and the app says **too many** attempts. //" → A/B card, ON "attempts"
`[B02 | 00:03–00:05 | HEAD]` · "This is AI System Design, number seven." → SeriesTag
`[B03 | SPLIT]` · "**H3** covers the whole **Earth**. // Uber likes it." → [S2] / the map
**Earth** is round. / Really.
`[B04 | HEAD]` · "Bye bye, sayonara!" with a wave

## 60-second cut
`[B01 | HEAD]` · "Click **resend** //"

## Sources
S2  https://www.uber.com/blog/h3/
    quote: "every // car / in memory"
'''
PLAIN = re.sub(r'\*\*(resend|too many|H3|Earth)\*\*', r'\1', SCRIPT)


def unmarked(script):
    """The same script as somebody would write it with no marks at all."""
    spoken = sm.clean(script)
    return spoken


class CleanTest(unittest.TestCase):
    def test_strips_breaths_beats_and_bold(self):
        out = sm.clean(SCRIPT)
        self.assertIn('"Click resend three times and the app says too many attempts."', out)
        self.assertIn('"H3 covers the whole Earth. Uber likes it."', out)
        self.assertIn("\nEarth is round. Really.\n", out)            # a continuation line that starts with a power word

    def test_only_spoken_text_changes(self):
        out = sm.clean(SCRIPT)
        for kept in ("**Brand:** 1", "→ A/B card, ON \"attempts\"", "[S2] / the map", "[B03 | SPLIT]",
                     'quote: "every // car / in memory"', "https://www.uber.com/blog/h3/"):
            self.assertIn(kept, out)

    def test_a_slash_inside_a_word_or_link_is_not_a_mark(self):
        line = '[B01 | HEAD] "A/B tests and TCP/IP, see https://x.dev or type /reel"'
        self.assertEqual(sm.clean(line), line)

    def test_an_older_script_without_marks_is_untouched(self):
        old = '[B01 | HEAD] "Namoshkar! The KYC check is NOT done, ZOMATO says."\n'
        self.assertEqual(sm.clean(old), old)
        self.assertEqual(sm.parse(old).warnings, [])
        caption = '### B01\nThe WHOLE fleet is IDLE.\n'
        self.assertEqual(sm.clean(caption), caption)

    def test_plain_caption_text_keeps_its_headings(self):
        self.assertEqual(sm.clean("### B01\nThe **cache** is stale. //\n"), "### B01\nThe cache is stale.\n")


def shouted(line, script=""):
    parsed = sm.parse(f'[B01 | HEAD] "{line} //"\n{script}')
    return re.search(r'\[B01 \| HEAD\] "(.*)"', parsed.text)[1], parsed


class CasingTest(unittest.TestCase):
    def test_a_word_seen_elsewhere_in_normal_case_wins(self):
        said, parsed = shouted("EARTH is big. ZOMATO knows it is HUGE.",
                               '[B02 | HEAD] "We love Earth, we use Zomato, a huge app."')
        self.assertEqual(said, "Earth is big. Zomato knows it is huge.")
        self.assertEqual(parsed.warnings, [])
        self.assertEqual([p["word"] for p in parsed.power], ["Earth", "Zomato", "huge"])

    def test_acronyms_glossary_units_and_vowelless_words_are_kept(self):
        said, parsed = shouted("The API, LLMS, UPI, ETA, ID, S2, H3, JWT, OTP, SQL, URL, AI, GPU, CDN, 1M and POSTGRESQL.",
                               "## Glossary\n- PostgreSQL")
        self.assertEqual(said, "The API, LLMs, UPI, ETA, ID, S2, H3, JWT, OTP, SQL, URL, AI, GPU, CDN, 1M and PostgreSQL.")
        self.assertEqual(parsed.warnings, [])
        self.assertEqual([p["word"] for p in parsed.power], ["LLMs", "PostgreSQL"])   # only what changed was shouted

    def test_the_caption_config_glossary_counts(self):
        self.assertIn("Kafka", sm.clean('[B01 | HEAD] "we use KAFKA //"', ["Kafka"]))

    def test_unsure_words_are_lowercased_capitalised_at_a_sentence_start_and_reported(self):
        said, parsed = shouted("NEVER do that. WHY would you WAIT? I'M done, UBER'S not.", '[B02 | HEAD] "ask Uber"')
        self.assertEqual(said, "Never do that. Why would you wait? I'm done, Uber's not.")
        self.assertEqual([re.search(r"'(\w+)'", w)[1] for w in parsed.warnings][:3], ["NEVER", "WHY", "WAIT"])
        self.assertEqual(len(parsed.warnings), 3)


class PowerAndBeatsTest(unittest.TestCase):
    def test_power_words_in_order_with_their_beat(self):
        self.assertEqual([(p["beat"], p["word"], p["index"]) for p in sm.power_words(SCRIPT)],
                         [("B01", "resend", 1), ("B01", "too", 8), ("B01", "many", 9),
                          ("B03", "H3", 0), ("B03", "Earth", 4), ("B03", "Earth", 8)])

    def test_beats_carry_the_beat_id_and_the_word_before(self):
        self.assertEqual([(b["beat"], b["after"]) for b in sm.beats(SCRIPT)], [("B01", "attempts"), ("B03", "Earth")])

    def test_the_short_cut_and_sources_are_not_counted_twice(self):
        self.assertEqual([b for b, _ in sm.spoken_beats(SCRIPT)], ["B01", "B02", "B03", "B04"])

    def test_more_than_two_in_a_sentence_is_reported(self):
        warnings = sm.parse('[B01 | HEAD] "**one** **two** **three** here. **four** **five** there."').warnings
        self.assertEqual(len(warnings), 1)
        self.assertIn("3 power words in one sentence", warnings[0])

    def test_cue_anchors_in_beat_tags_lose_their_marks(self):
        self.assertEqual(parse_beats('[B07 | SPLIT | scan="**poori** table //"] x')[0]["rest"], ' scan="poori table"')

    def test_hindi_scripts_use_the_same_parser(self):
        script = '# Hindi script\n[B01 | HEAD] aapka **bill** / zyada hai //\n[B02 | HEAD] yeh hai AI System Design, number saat.\n'
        self.assertEqual(hindi_text.script_beats(script),
                         [("B01", "aapka bill zyada hai"), ("B02", "yeh hai AI System Design, number saat.")])
        self.assertEqual([(p["beat"], p["word"]) for p in sm.power_words(script)], [("B01", "bill")])


def say(text):
    """Heard words, one every half second: what the transcript holds (never a mark)."""
    return [[0.5 + i * 0.5, 0.9 + i * 0.5, re.sub(r"[^\w'-]", "", w)] for i, w in enumerate(text.split())]


class CaptionsTest(unittest.TestCase):
    def build(self, script, caption_text, config=None):
        with tempfile.TemporaryDirectory() as td:
            heard = say(" ".join(said for _, said in sm.spoken_beats(SCRIPT)))
            write_json(os.path.join(td, "work", "words.json"), heard)
            write(os.path.join(td, "script.md"), script)
            work = os.path.join(td, "work")
            write(os.path.join(work, "transcript", "caption_text.md"), caption_text)
            write_json(os.path.join(work, "edl.json"), {"segments": [[0, 40]]})
            write_json(os.path.join(work, "config", "build_timeline.json"), config or {})
            os.makedirs(os.path.join(work, "remotion", "public", "data"))
            log = py("captions/build_timeline.py", "words.json", "1.0", cwd=work).stdout
            timeline = read_json(os.path.join(work, "remotion", "public", "data", "timeline.json"))
            py("captions/make_srt.py", "--out", "out.srt", cwd=work)
            with open(os.path.join(work, "out.srt"), encoding="utf-8") as f:
                return timeline, f.read(), log

    def test_a_marked_script_aligns_like_its_unmarked_version(self):
        marked_text = "### B01\nClick **resend** three times / and the app says TOO MANY attempts. //\n" + sm.caption_text(SCRIPT).split("\n\n", 1)[1]
        marked, _, marked_log = self.build(SCRIPT, marked_text)
        plain, _, plain_log = self.build(unmarked(SCRIPT), sm.caption_text(unmarked(SCRIPT)))
        timing = lambda tl: [(w["raw"].lower(), w["s"], w["e"], w["b"]) for w in tl["words"]]
        self.assertEqual(timing(marked), timing(plain))
        for log in (marked_log, plain_log):
            self.assertNotRegex(log, r"REPLACE|MISSING|EXTRA|FILLED")

    def test_no_mark_reaches_the_timeline_words_or_the_srt(self):
        timeline, srt, _ = self.build(SCRIPT, SCRIPT.split("## Sources")[0] and sm.caption_text(SCRIPT))
        words = " ".join(f"{w['raw']} {w['w']}" for w in timeline["words"])
        for text in (words, re.sub(r"\d\d:\d\d:\d\d,\d{3} --> \d\d:\d\d:\d\d,\d{3}", "", srt)):
            self.assertNotRegex(text, r"\*\*|(?<!\S)//?(?!\S)")

    def test_only_caps_on_heard_occurrences_can_highlight(self):
        script = SCRIPT.replace("**resend**", "RESEND").replace("**too many**", "TOO MANY")
        timeline, _, _ = self.build(script, sm.caption_text(script), {"highlights": ["resend", "sayonara"]})
        lit = [(w["b"], w["w"]) for w in timeline["words"] if w["hl"]]
        self.assertEqual(lit, [("B01", "resend"), ("B01", "too"), ("B01", "many")])

    def test_missing_and_replaced_tokens_are_listed_without_inventing_timing(self):
        script = SCRIPT.replace("Click **resend**", "Click AGAIN LATER")
        timeline, _, _ = self.build(script, sm.caption_text(script))
        self.assertFalse(any(w["hl"] for w in timeline["words"]))
        self.assertEqual([(m["word"], m["skip"]) for m in timeline["emphasis"]],
                         [("again", "unmatched"), ("later", "unmatched")])

    def test_caps_without_slashes_keep_occurrence_and_ordinary_case(self):
        script = '[B03 | SPLIT] "H3 covers the whole Earth. Uber likes it. EARTH is round."'
        timeline, _, _ = self.build(script, sm.caption_text(script))
        earth = [w for w in timeline["words"] if w["w"].lower() == "earth"]
        self.assertEqual([w["hl"] for w in earth], [False, True])
        self.assertEqual(earth[1]["w"], "Earth")

    def test_a_warn_word_stays_a_warn_word(self):
        script = SCRIPT.replace("**too many**", "TOO MANY")
        timeline, _, _ = self.build(script, sm.caption_text(script), {"warn": ["too many"]})
        self.assertEqual([w["hl"] for w in timeline["words"] if w["warn"]], [False, False])

    def test_the_series_tag_shows_as_a_number(self):
        text = sm.caption_text(SCRIPT).replace("Design, number", "Design number")
        timeline, srt, _ = self.build(SCRIPT, text, {"num": {"7": "seven"},
                                                     "display": [["design number seven", ["Design", "#7", ""]]]})
        self.assertIn("AI System Design #7.", re.sub(r"\s+", " ", srt))
        self.assertNotIn("number", srt)

    def test_ctc_scan_reads_a_marked_script_like_the_plain_one(self):
        with tempfile.TemporaryDirectory() as td:
            heard = " ".join(f"{w}@{i + 1}.0" for i, w in enumerate(re.findall(r"[a-z0-9']+", " ".join(
                s for _, s in sm.spoken_beats(SCRIPT)).lower())))
            write(os.path.join(td, "ctc.txt"), f"[0-8] {heard}\n")
            write(os.path.join(td, "a.md"), SCRIPT)
            write(os.path.join(td, "b.md"), unmarked(SCRIPT))
            a, b = (py("captions/ctc_scan.py", "ctc.txt", name, cwd=td).stdout for name in ("a.md", "b.md"))
        self.assertEqual(a, b)
        self.assertIn("ratio 1.0", a)

    def test_caption_text_never_overwrites_hand_edits(self):
        with tempfile.TemporaryDirectory() as td:
            write(os.path.join(td, "script.md"), SCRIPT)
            py("script_marks.py", "script.md", "--caption-text", "c.md", cwd=td)
            with open(os.path.join(td, "c.md")) as f:
                self.assertIn("### B03\nH3 covers the whole Earth.", f.read())
            self.assertEqual(py("script_marks.py", "script.md", "--caption-text", "c.md", cwd=td, check=False).returncode, 1)


class HeldPauseTest(unittest.TestCase):
    """build_cfg + build_edl: the `//` pause is held, the other one is tightened."""
    SPANS = [(1.0, 2.0), (3.0, 4.0), (5.0, 6.0)]

    def cut(self, script, spans=SPANS, **config):
        with tempfile.TemporaryDirectory() as td:
            work = os.path.join(td, "work")
            for folder in ("transcript", "audio", "config"):
                os.makedirs(os.path.join(work, folder))
            speech_wav(os.path.join(work, "audio", "clean.wav"), spans, 8.0)
            write(os.path.join(td, "script.md"), script)
            write_json(os.path.join(work, "transcript", "script_beats.json"), [["B01", ""], ["B02", ""], ["B03", ""]])
            write(os.path.join(work, "transcript", "script_plain.md"), "First line.\nSecond line.\nThird line.\n")
            ctc = " ".join(f"{w}@{spans[i // 2][0] + 0.05 + 0.4 * (i % 2):.2f}" for i, w in
                           enumerate("first line second line third line".split()))
            write(os.path.join(work, "transcript", "ctc_src.txt"), f"[0-8] {ctc}\n")
            write_json(os.path.join(work, "config", "build_cfg.json"), {"first": 0.9, "bye_end": spans[-1][1], **config})
            log = py("cut/build_cfg.py", cwd=work).stdout
            py("cut/build_edl.py", "config/build_edl.json", cwd=work)
            return read_json(os.path.join(work, "config", "build_edl.json")), read_json(os.path.join(work, "edl.json"))["segments"], log

    def script(self, mark):
        return f'[B01 | HEAD] "First line. {mark}"\n[B02 | HEAD] "Second line."\n[B03 | HEAD] "Third line."\n'

    def pauses(self, segments, spans):
        """the silence left between neighbouring speech spans in the cut"""
        def out(t):
            done = 0.0
            for a, b in segments:
                if a <= t <= b:
                    return done + t - a
                done += b - a
            raise AssertionError(f"{t} was cut")
        return [out(b[0] + 0.02) - out(a[1] - 0.02) - 0.04 for a, b in zip(spans, spans[1:])]

    def test_the_beat_pause_is_held_and_the_rest_are_tightened(self):
        cfg, segments, log = self.cut(self.script("//"))
        self.assertIn([3.0, 0.45], [[round(t, 1), g] for t, g in cfg["long_before"]])
        _, plain, _ = self.cut(self.script("/"))
        held, tight = self.pauses(segments, self.SPANS)
        was = self.pauses(plain, self.SPANS)[0]
        # measured on the audio: build_edl pads speech and snaps to frames, so a target lands a little long
        self.assertTrue(0.4 <= held <= 0.51, held)
        self.assertGreater(held - was, 0.05)
        self.assertLess(tight, held)
        self.assertIn("// beats held at 0.45 s", log)

    def test_without_the_mark_both_are_tightened(self):
        _, segments, _ = self.cut(self.script("/"))
        for pause in self.pauses(segments, self.SPANS):
            self.assertLess(pause, 0.45)           # from 1 s in the source

    def test_a_beat_with_too_little_silence_is_reported(self):
        _, _, log = self.cut(self.script("//"), spans=[(1.0, 2.0), (2.2, 3.2), (4.5, 5.5)])
        self.assertIn("too little silence", log)

    def test_extra_long_before_still_overrides(self):
        _, segments, _ = self.cut(self.script("//"), extra_long_before=[[3.0, 0.7]])
        self.assertTrue(self.pauses(segments, self.SPANS)[0] > 0.6)


class TeleprompterTest(unittest.TestCase):
    def render(self, script=SCRIPT):
        return tp.render(script)[0]

    def test_spoken_lines_only_power_in_caps_marks_kept(self):
        lines = self.render().split("\n")
        self.assertEqual(lines[2:], [
            "Click RESEND three times / and the app says TOO MANY attempts. //", "",
            "This is AI System Design, number seven.", "",
            "H3 covers the whole EARTH. //", "Uber likes it.", "EARTH is round. /", "Really.", "",
            "Bye bye, sayonara!", ""])

    def test_word_count_and_time(self):
        words = sum(len(said.split()) for _, said in sm.spoken_beats(SCRIPT))
        self.assertEqual(words, 33)
        # 33 words at 160 wpm = 12.4 s, plus two beats at 0.45 s = 13.3 s
        self.assertEqual(self.render().split("\n")[0], "33 words · about 0:13 at 160 wpm (includes 2 // beats at 0.45 s)")
        long = '[B01 | HEAD] "' + "word " * 320 + '//"\n'
        self.assertIn("320 words · about 2:00", self.render(long))

    def test_pasting_it_back_gives_the_same_words(self):
        body = self.render().split("\n", 2)[2]
        pasted = "".join(f'[B0{n} | HEAD] "{" ".join(block.split())}"\n' for n, block in enumerate(body.strip().split("\n\n"), 1))
        back = sm.parse(pasted + "## Glossary\n- H3, Earth\n")
        self.assertEqual([" ".join(b["words"]) for b in back.beats], [said for _, said in sm.spoken_beats(SCRIPT)])

    def test_cli_writes_both_files_when_there_is_a_hindi_script(self):
        with tempfile.TemporaryDirectory() as td:
            project = os.path.join(td, "projects", "demo")
            write(os.path.join(project, "script.md"), SCRIPT)
            py("teleprompter.py", project, cwd=td)
            self.assertFalse(os.path.exists(os.path.join(project, "work", "teleprompter_hi.txt")))
            write(os.path.join(project + "-hi", "script.md"), "# Hindi script\n[B01 | HEAD] aapka **bill** zyada hai //\n")
            py("teleprompter.py", project, cwd=td)
            with open(os.path.join(project, "work", "teleprompter_hi.txt")) as f:
                self.assertIn("aapka BILL zyada hai //", f.read())


class HouseNumbersTest(unittest.TestCase):
    def test_the_tool_constants_agree_with_claude_md(self):
        with open(os.path.join(REPO, "CLAUDE.md"), encoding="utf-8") as f:
            house = f.read()
        self.assertIn(f"≥ {sm.WPM} wpm", house)
        low, high = (float(v) for v in re.search(r"`//` beats ([\d.]+)–([\d.]+) s", house).groups())
        self.assertTrue(low <= sm.BEAT_PAUSE_S <= high)

    def test_the_template_example_follows_its_own_rules(self):
        with open(os.path.join(REPO, "templates", "script-reel.md"), encoding="utf-8") as f:
            example = re.search(r"Three lines:\n```\n(.*?)\n```", f.read(), re.S)[1].split("\n")
        self.assertEqual(len(example), 3)
        script = "".join(f'[B0{n} | HEAD] "{line}"\n' for n, line in enumerate(example, 1))
        parsed = sm.parse(script)
        self.assertEqual(parsed.warnings, [])
        self.assertEqual(len(parsed.pauses), 2)


if __name__ == "__main__":
    unittest.main()
