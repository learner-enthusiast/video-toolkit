import json
import os
import tempfile
import unittest

from tests.tool_fixtures import py, speech_wav, write_json
from tools.cut import pace


def words_at(wpm, seconds):
    return round(wpm * seconds / 60)


class PlanTest(unittest.TestCase):
    def test_slow_speaker_in_short_video_speeds_up_to_160(self):
        r = pace.plan(words_at(125, 120), 120)
        self.assertEqual(r["k"], 1.28)
        self.assertGreaterEqual(r["wpm_final"], 159.9)
        self.assertTrue(r["fits"])

    def test_fast_cut_stays_at_1x(self):
        r = pace.plan(words_at(170, 120), 120)
        self.assertEqual(r["k"], 1.0)
        self.assertEqual(r["action"], "ok")

    def test_length_needs_more_than_floor_but_within_cap(self):
        # 150 wpm needs 1.07 for the floor; 200 s + 2 s card over 179 needs 200/177 = 1.13
        r = pace.plan(words_at(150, 200), 200)
        self.assertEqual(r["k_floor"], 1.07)
        self.assertEqual(r["k_length"], 1.13)
        self.assertEqual(r["k"], 1.13)
        self.assertTrue(r["fits"])
        self.assertFalse(r["capped"])

    def test_floor_above_cap_is_capped(self):
        r = pace.plan(words_at(110, 100), 100)
        self.assertEqual(r["k_floor"], 1.46)
        self.assertEqual(r["k"], 1.3)
        self.assertTrue(r["capped"])
        self.assertTrue(r["fits"])

    def test_over_limit_at_cap_asks_for_cut_lines(self):
        r = pace.plan(words_at(170, 260), 260)
        self.assertEqual(r["k"], 1.3)
        self.assertEqual(r["action"], "cut_lines")
        self.assertFalse(r["fits"])

    def test_rounding_is_always_up(self):
        self.assertEqual(pace.ceil2(1.281), 1.29)
        self.assertEqual(pace.ceil2(160 / 125), 1.28)
        self.assertEqual(pace.ceil2(1.0), 1.0)
        r = pace.plan(1000, 400, limit=None)  # 150 wpm -> 1.0667
        self.assertEqual(r["k"], 1.07)

    def test_never_slows_down_and_long_form_has_no_length_limit(self):
        r = pace.plan(2000, 600, limit=None)  # 200 wpm
        self.assertEqual(r["k"], 1.0)
        self.assertEqual(r["action"], "ok")


class WordsTest(unittest.TestCase):
    def test_only_tokens_with_a_letter_or_digit_count(self):
        self.assertEqual(pace.count_words("Hello — world, 42 % ... a-b //"), 4)

    def test_transcript_formats(self):
        with tempfile.TemporaryDirectory() as td:
            seg = os.path.join(td, "seg.json")
            write_json(seg, {"segments": [{"words": [{"word": " hi"}, {"word": " there"}]}, {"text": "one two three"}]})
            self.assertEqual(pace.transcript_words(seg), 5)
            txt = os.path.join(td, "t.txt")
            with open(txt, "w") as f:
                f.write("namaste dosto — aaj ka topic\n")
            self.assertEqual(pace.transcript_words(txt), 5)
            timed = os.path.join(td, "cut_roman.txt")  # `start end word` lines: the times are not words
            with open(timed, "w") as f:
                f.write("    0.00     0.26  How\n    0.26     0.56  does\n    8.04     9.00  2.8\n    9.00     9.22  MB\n")
            self.assertEqual(pace.transcript_words(timed), 4)

    def test_script_words_skip_marks_and_other_sections(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "script.md")
            with open(p, "w") as f:
                f.write("# T\n\n`[00:00–00:05 | HEAD | A]`\n\"One two // three.\"\n")
            self.assertEqual(pace.script_words(p), 3)


class CliTest(unittest.TestCase):
    def test_edl_length_includes_holds(self):
        with tempfile.TemporaryDirectory() as td:
            write_json(os.path.join(td, "edl.json"), {"segments": [[0, 10], [20, 30]]})
            write_json(os.path.join(td, "holds.json"), {"holds_1x_frames": [[100, 15]], "speed": 1.0})
            self.assertEqual(pace.edl_seconds(os.path.join(td, "edl.json")), 20.5)

    def test_cli_prints_one_json_line_and_exit_code(self):
        r = py("cut/pace.py", "--words", "250", "--cut-seconds", "100", check=False)
        self.assertEqual(r.returncode, 0)
        out = json.loads(r.stdout.strip())
        self.assertEqual(out["k"], 1.07)
        r = py("cut/pace.py", "--words", "700", "--cut-seconds", "260", check=False)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(json.loads(r.stdout.strip())["action"], "cut_lines")

    def test_check_mode_reports_wpm_and_held_at_cap(self):
        with tempfile.TemporaryDirectory() as td:
            final = os.path.join(td, "final.wav")  # 52 s: 50 s of speech + 2 s end card
            speech_wav(final, [(0, 50)], 52.0)
            ok = py("cut/pace.py", "--check", final, "--words", "134", check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout)  # 160.8 wpm
            self.assertEqual(json.loads(ok.stdout)["wpm_final"], 160.8)
            slow = py("cut/pace.py", "--check", final, "--words", "100", check=False)
            self.assertEqual(slow.returncode, 2)
            held = py("cut/pace.py", "--check", final, "--words", "100", "--speed", "1.3", check=False)
            self.assertEqual(held.returncode, 0)
            self.assertTrue(json.loads(held.stdout)["held_at_cap"])
            rough = os.path.join(td, "roughcut_preview.wav")  # no end card in the file
            speech_wav(rough, [(0, 50)], 50.0)
            r = json.loads(py("cut/pace.py", "--check", rough, "--words", "134").stdout)
            self.assertEqual(r["final_seconds"], 52.0)


if __name__ == "__main__":
    unittest.main()
