"""tools/prep.py: Prep without Claude on a normal run, and the cases it hands to Claude."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from tools import prep  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402

# A Google-Docs export: escaped brackets, bold headings, the hook block riding on B01's line.
DOCS = r"""# **Build: How caches work (9:16 reel)**
**Final video ≤ 2:59. Pace ≥ 160 wpm (`tools/cut/pace.py`); speed-up never above 1.3x.**
**Brand:** 3
**Hindi brand:** 3
**Notes:**
- CAPS words in the script are the caption accent-highlight words.
# **Script**
\[B01 | 00:00–00:04 | SPLIT | HOOK\] · "Your app has a MILLION users and the CPU is fine" HOOK TEXT: Why is it **fast**? (accent phrase: "fast") HOOK VISUAL: A request racing past a database.
\[B02 | 00:04–00:08 | FULL\] · "Then Redis keeps hot keys in memory on port 6379." → The cache sits in front of the database.
\[B03 | 00:08–00:10 | HEAD\] · "Bye bye, sayonara!" → Sign-off with a wave.
## **Sources**
```
S2  https://example.com/redis
    beat: B02 · use: visual · priority: must
```
# **Hindi script**
\[B01 | SPLIT | HOOK\] Your app has a MILLION users \[B02 | FULL\] Redis hot keys memory mein rakhta hai. \[B03 | HEAD\] Bye bye, sayonara!
"""

TEMPLATE = """# Build: Rate limits (9:16 reel)

**Brand:** 1

---

# Script

`[00:00–00:04 | SPLIT | HOOK]`
HOOK TEXT: Why did the app **block** you?
HOOK VISUAL: A login form flashing red.

`[B01 | 00:00–00:03 | SPLIT]` · "Click resend OTP three times / and the app says **too many** attempts. //" → The limit is per user.
`[B02 | 00:03–00:05 | HEAD]` · "Bye bye, sayonara!" → Sign-off.
"""


class ConvertTest(unittest.TestCase):
    def test_google_docs_prompt(self):
        md, spoken, hindi, meta = prep.convert(DOCS)
        self.assertEqual(meta["beats"], 3)
        self.assertTrue(meta["sources"])
        self.assertEqual(meta["brand"], "3")
        self.assertIn("HOOK TEXT: Why is it **fast**?", md)
        self.assertIn("HOOK VISUAL: A request racing past a database.", md)
        self.assertIn('`[B01 | 00:00–00:04 | SPLIT]` · "Your app has a **MILLION** users and the CPU is fine"', md)
        self.assertIn("S2  https://example.com/redis", md)
        self.assertIn("Redis", meta["names"])
        self.assertEqual(prep.glossary(["So a user in Los Angeles searched. Tinder's filter, Google's S2."])[0],
                         ["Los Angeles", "Tinder", "Google", "S2"])
        self.assertIn("6379", md.split("Numbers as digits:")[1].splitlines()[0])
        prep.check_script(md, spoken, DOCS)
        self.assertIn("[B02 | FULL]", hindi)

    def test_template_prompt(self):
        md, spoken, hindi, meta = prep.convert(TEMPLATE)
        self.assertEqual(meta["beats"], 2)
        self.assertIsNone(hindi)
        self.assertIn('"Click resend OTP three times / and the app says **too many** attempts. //"', md)
        self.assertIn("OTP", md)   # no CAPS rule in the notes: OTP stays as written
        self.assertNotIn("**OTP**", md)
        prep.check_script(md, spoken, TEMPLATE)

    def test_prose_sources_need_claude(self):
        prose = DOCS.split("## **Sources**")[0] + "## **Sources**\n- B02: Redis docs — https://example.com/redis\n"
        with self.assertRaises(prep.Stop) as e:
            prep.convert(prose)
        self.assertEqual(e.exception.code, prep.NEEDS_CLAUDE)

    def test_no_hook_needs_claude(self):
        with self.assertRaises(prep.Stop):
            prep.convert(TEMPLATE.replace("HOOK TEXT", "TEXT").replace("HOOK VISUAL", "VISUAL"))

    def test_spoken_lines_must_be_verbatim(self):
        md, spoken, _, _ = prep.convert(TEMPLATE)
        with self.assertRaises(prep.Stop):
            prep.check_script(md, spoken + ["a line that is not in the prompt"], TEMPLATE)

    def test_hindi_prompt_is_one_beat_per_line(self):
        _, _, hindi, _ = prep.convert(DOCS)
        lines = [l for l in prep.hindi_prompt(hindi, "3").splitlines() if l.startswith("[B")]
        self.assertEqual(len(lines), 3)

    def test_accent_keeps_acronyms_and_marked_words(self):
        self.assertEqual(prep.accent("the CPU stayed HIGH", True), "the CPU stayed **HIGH**")
        self.assertEqual(prep.accent("already **BOLD** here", True), "already **BOLD** here")
        self.assertEqual(prep.accent("TIME ZONES", True), "**TIME ZONES**")


def report(**over):
    r = {"run_id": "r1", "status": "succeeded", "input": "IN", "output": "OUT", "mode": "quality",
         "stages": {"wpe": "processed", "deepfilternet3": "processed", "mastering": "processed"},
         "dereverberation": {"applied": True, "predicted_reverb_energy_db": -31.0},
         "speech_enhancement": {"model": "DeepFilterNet3", "backend": "/bin/deep-filter", "device": "cuda:0",
                                "real_time_factor": 0.01},
         "duration_delta_seconds": 0.0, "output_measurements": {"integrated_lufs": -16.2, "true_peak_dbtp": -1.5},
         "input_clipping_suspected": False, "output_clipping_suspected": False,
         "warnings": ["mono decode peaked at +1.08 dBFS; applied -4.08 dB headroom before processing"],
         "tone_change_db": {"80-300Hz": -1.3, "3000-6000Hz": 2.2}, "production_gate": {"automated_checks_passed": True}}
    r.update(over)
    return r


class GateTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        d = self.td.name
        self.rec = {"raw": os.path.join(d, "raw.mp4"), "wav": os.path.join(d, "clean.wav"),
                    "report": os.path.join(d, "report.json")}
        for k in ("raw", "wav"):
            open(self.rec[k], "w").close()
        self.write(report())

    def tearDown(self):
        self.td.cleanup()

    def write(self, r, status="succeeded", run_id="r1"):
        r = {**r, "input": r["input"].replace("IN", self.rec["raw"]), "output": r["output"].replace("OUT", self.rec["wav"])}
        prep.write_text(self.rec["report"], json.dumps(r))
        prep.write_text(self.rec["wav"] + ".run-status.json", json.dumps({"status": status, "run_id": run_id}))

    def test_a_good_report_passes(self):
        bad, info = prep.gate_problems(self.rec)
        self.assertEqual(bad, [])
        self.assertEqual(info["tone_max"], 2.2)

    def test_each_failed_check_is_named(self):
        cases = [({"mode": "balanced"}, "mode"), ({"duration_delta_seconds": 0.05}, "duration"),
                 ({"output_measurements": {"integrated_lufs": -18.5, "true_peak_dbtp": -1.5}}, "LUFS"),
                 ({"warnings": ["clipping on input"]}, "warnings"), ({"tone_change_db": {"80-300Hz": 7.0}}, "tone"),
                 ({"stages": {"wpe": "processed", "deepfilternet3": "failed"}}, "stages")]
        for over, word in cases:
            with self.subTest(word=word):
                self.write(report(**over))
                bad, _ = prep.gate_problems(self.rec)
                self.assertTrue(any(word in b for b in bad), bad)

    def test_a_stale_run_status_fails(self):
        self.write(report(), run_id="other")
        bad, _ = prep.gate_problems(self.rec)
        self.assertTrue(any("run-status" in b for b in bad))


class InventoryTest(unittest.TestCase):
    def inv(self, *names):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "raw"))
            for n in names:
                open(os.path.join(d, "raw", n), "w").close()
            return prep.inventory(d)

    def test_english_and_hindi(self):
        r = self.inv("english.mp4", "hindi.mp4", "raw_thumbnail.jpg")
        self.assertTrue(r["en"].endswith("english.mp4") and r["hi"].endswith("hindi.mp4"))

    def test_two_english_recordings_need_claude(self):
        with self.assertRaises(prep.Stop) as e:
            self.inv("take1.mp4", "take2.mp4")
        self.assertEqual(e.exception.code, prep.NEEDS_CLAUDE)

    def test_named_recording_wins_over_supplied_clips(self):
        self.assertTrue(self.inv("english.mp4", "upper.mp4", "lower.mp4")["en"].endswith("english.mp4"))
        with self.assertRaises(prep.Stop):
            self.inv("take1.mp4", "upper.mp4")


class AutopilotHookTest(unittest.TestCase):
    def test_prep_py_output_reaches_the_driver(self):
        with tempfile.TemporaryDirectory() as d:   # not a project: prep.py exits 1 with a FAIL line
            pilot = ap.Pilot(d, None, True)
            rc, out = pilot.prep_py(d)
            self.assertEqual(rc, 1)
            self.assertIn("FAIL setup", out)


if __name__ == "__main__":
    unittest.main()
