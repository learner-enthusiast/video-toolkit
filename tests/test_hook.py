"""Mute-proof hook (pipeline/hook.md): the cue block stays out of beats, speech and captions; Mute test rules."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools import script_marks
from tools.qa import mute_test as mt
from tools.script_beats import id_problems, parse_beats

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = """## Glossary
- Zoom, wifi

`[00:00–00:04 | SPLIT | HOOK]`
HOOK TEXT: 100 PEOPLE ON ZOOM. / WHY DOESN'T YOUR **WIFI** DIE?
HOOK SWAP @3.8s: 3 DESIGNS. 1 SURVIVES.
HOOK VISUAL: 100-tile Zoom grid, one tile "Uncle (muted)", wifi icon full bars at ~2s

`[B01 | 00:00–00:05 | SPLIT]` · "A hundred people join one call. //" → grid
`[B02 | 00:05–00:09 | HEAD]` · "Your wifi survives."
"""


def box(x0, y0, x1, y1):
    return [x0 / 1080, y0 / 1920, x1 / 1080, y1 / 1920]


CFG = {"lines": ["100 people on Zoom.", "Why doesn't your wifi die?"], "swap_lines": [], "swap_s": None, "end_s": 4.0}
HEAD = [["100 people on Zoom.", 0.99, box(200, 320, 750, 390)], ["Why doesn't your wifi die?", 0.99, box(120, 400, 830, 470)]]
WORDS = [(0.1, "A"), (0.3, "hundred"), (0.6, "people"), (0.9, "join"), (3.6, "one"), (4.0, "call.")]


def run(cfg=CFG, ocr=None, contrast=7.0):
    ocr = ocr if ocr is not None else {0.0: HEAD, 1.0: HEAD, 2.0: HEAD, 4.0: []}
    return {c["check"]: c for c in mt.evaluate(cfg, ocr, WORDS, lambda t, b: contrast)}


def failed(result):
    return sorted(name for name, c in result.items() if not c["pass"])


class HookCueParsingTest(unittest.TestCase):
    def test_hook_tag_is_not_a_beat(self):
        beats = parse_beats(SCRIPT)
        self.assertEqual([b["id"] for b in beats], ["B01", "B02"])
        self.assertEqual(id_problems([b["id"] for b in beats]), [])

    def test_hook_lines_are_not_spoken(self):
        parsed = script_marks.parse(SCRIPT)
        self.assertEqual([b["beat"] for b in parsed.beats], ["B01", "B02"])
        said = " ".join(w for b in parsed.beats for w in b["words"])
        self.assertEqual(said, "A hundred people join one call. Your wifi survives.")
        self.assertEqual(parsed.power, [])
        self.assertEqual(len(parsed.pauses), 1)
        # the cue block is left as written: no `/` read as a breath, no capitals re-cased
        self.assertIn("HOOK TEXT: 100 PEOPLE ON ZOOM. / WHY DOESN'T YOUR **WIFI** DIE?", parsed.text)

    def test_hook_lines_directly_under_a_beat_are_not_spoken(self):
        text = '`[B01 | HEAD]` · "Hello there."\nHOOK TEXT: NOT SPOKEN\n'
        self.assertEqual(script_marks.spoken_beats(text), [("B01", "Hello there.")])

    def test_srt_keeps_the_lines_spoken_during_the_hook(self):
        words = [{"w": w, "p": "", "s": i * 15, "e": i * 15 + 12} for i, w in enumerate("A hundred people join one call".split())]
        with tempfile.TemporaryDirectory() as td:
            Path(td, "t.json").write_text(json.dumps({"words": words}))
            subprocess.run([sys.executable, str(ROOT / "tools/captions/make_srt.py"), "--timeline", f"{td}/t.json",
                            "--out", f"{td}/o.srt"], check=True, capture_output=True)
            srt = Path(td, "o.srt").read_text()
        self.assertTrue(srt.startswith("1\n00:00:00,000"))
        self.assertIn("A hundred people join one call", srt.replace("\n", " "))


class MuteTestRulesTest(unittest.TestCase):
    def test_contrast_uses_actual_draft_dimensions(self):
        from PIL import Image, ImageDraw

        with tempfile.TemporaryDirectory() as td:
            for width, height in [(540, 960), (1080, 1920)]:
                with self.subTest(width=width):
                    image = Image.new("RGB", (width, height), "black")
                    ImageDraw.Draw(image).rectangle((width // 4, height // 4, width // 2 - 1,
                                                    height // 2 - 1), fill="white")
                    path = Path(td, f"{width}.png")
                    image.save(path)
                    self.assertAlmostEqual(mt.contrast_of(str(path), [0.25, 0.25, 0.75, 0.5]), 21.0)

    def test_a_good_hook_passes(self):
        self.assertEqual(failed(run()), [])

    def test_headline_missing_at_frame_0(self):
        self.assertEqual(failed(run(ocr={0.0: HEAD[:1], 1.0: HEAD, 2.0: HEAD, 4.0: []})), ["headline readable from frame 0"])

    def test_there_is_no_hard_word_or_line_limit(self):
        long = {**CFG, "lines": ["one two three four five", "six seven eight nine ten"]}
        check = {c["check"]: c for c in mt.evaluate(long, {0.0: []}, WORDS, lambda t, b: 10.0)}["word and timing limits"]
        self.assertTrue(check["pass"])
        self.assertNotIn("warnings", check)
        self.assertEqual(mt.block_problems("h", ["a", "b", "c", "d"]), [])
        self.assertEqual(mt.block_problems("h", [""]), ["h: no words"])

    def test_a_very_long_headline_only_warns(self):
        self.assertEqual(mt.block_warnings("h", ["a", "b", "c"]), [])
        self.assertEqual(len(mt.block_warnings("h", ["a", "b", "c", "d"])), 1)
        self.assertEqual(len(mt.block_warnings("h", [" ".join(["word"] * 15)])), 1)
        long = {**CFG, "lines": [" ".join(["word"] * 15)]}
        check = {c["check"]: c for c in mt.evaluate(long, {0.0: []}, WORDS, lambda t, b: 10.0)}["word and timing limits"]
        self.assertTrue(check["pass"] and check["warnings"])

    def test_swap_timing_and_end(self):
        swap = {**CFG, "swap_lines": ["3 designs. 1 survives."], "swap_s": 3.8, "end_s": 5.0}
        shown = [["3 designs. 1 survives.", 0.99, box(150, 330, 800, 420)]]
        self.assertEqual(failed(run(cfg=swap, ocr={0.0: HEAD, 1.0: HEAD, 2.0: HEAD, 4.0: shown})), [])
        self.assertIn("word and timing limits", failed(run(cfg={**swap, "end_s": 4.2})))
        self.assertIn("headline readable from frame 0", failed(run(cfg=swap, ocr={0.0: HEAD, 4.0: HEAD})))

    def test_caption_during_the_hook(self):
        caption = [["hundred people", 0.99, box(300, 1090, 780, 1170)]]
        self.assertEqual(failed(run(ocr={0.0: HEAD, 1.0: HEAD + caption})), ["no captions during the hook"])

    def test_graphic_text_that_is_not_spoken_is_allowed(self):
        self.assertEqual(failed(run(ocr={0.0: HEAD + [["Uncle (muted)", 0.9, box(300, 900, 600, 950)]]})), [])

    def test_headline_outside_the_safe_zone(self):
        high = [[HEAD[0][0], 0.99, box(200, 150, 750, 220)], HEAD[1]]
        self.assertEqual(failed(run(ocr={0.0: high})), ["headline inside the safe zone"])

    def test_late_caption_outside_the_safe_zone(self):
        low = [["one call", 0.99, box(380, 1450, 700, 1530)]]
        self.assertEqual(failed(run(ocr={0.0: HEAD, 4.0: low})), ["captions after the hook inside the safe zone"])

    def test_lower_right_cut_out(self):
        self.assertFalse(mt.outside_safe(box(65, 1000, 1015, 1100)))   # symmetric column above the rail
        self.assertTrue(mt.outside_safe(box(300, 1100, 900, 1140)))    # action column
        self.assertFalse(mt.outside_safe(box(300, 1100, 880, 1140)))
        self.assertTrue(mt.outside_safe(box(300, 1160, 880, 1240)))

    def test_low_contrast(self):
        self.assertEqual(failed(run(contrast=2.0)), ["headline contrast"])


class OverlayTest(unittest.TestCase):
    ITEMS = [["Why doesn't your", 0.99, box(150, 330, 990, 420)]]

    def run_overlay(self, items):
        from PIL import Image
        with tempfile.TemporaryDirectory() as out:
            still = f"{out}/still.jpg"
            Image.new("RGB", (1080, 1920)).save(still)
            checks = mt.overlay_checks({"lines": ["Why doesn't your"]}, items, still, out)
            return checks, sorted(p.name for p in Path(out).glob("still_0.0_*"))

    def test_centred_headline_is_clear_under_both(self):
        checks, stills = self.run_overlay(self.ITEMS)
        self.assertEqual([c["pass"] for c in checks], [True, True])
        self.assertEqual(stills, ["still_0.0_instagram-reels.jpg", "still_0.0_youtube-shorts.jpg"])

    def test_headline_under_the_top_bar_fails(self):
        checks, _ = self.run_overlay([["Why doesn't your", 0.99, box(150, 100, 900, 200)]])
        self.assertEqual([c["pass"] for c in checks], [False, False])


class BrandTokenTest(unittest.TestCase):
    def theme(self, body):
        d = tempfile.mkdtemp()
        Path(d, "brand9.ts").write_text("export const brand9 = {\n" + body + "\n};\n")
        return {c["check"].split()[-1]: c for c in mt.token_checks(9, d)}

    def test_every_brand_passes(self):
        for n in (1, 2, 3, 4):
            with self.subTest(brand=n):
                self.assertTrue(all(c["pass"] for c in mt.token_checks(n)))

    def test_block_accent_is_checked_on_its_block(self):
        got = self.theme("  captionHl: 'block',\n  hookSurface: '#FFFFFF',\n  hookText: '#111111',\n"
                         "  hookHlBg: '#FFEE00',\n  hookHlText: '#FFFFFF',")
        self.assertFalse(got["hookHlText/hookHlBg"]["pass"])
        self.assertTrue(got["hookText/hookSurface"]["pass"])

    def test_text_accent_is_checked_on_the_card(self):
        got = self.theme("  captionHl: 'text',\n  hookSurface: '#1D2431',\n  hookText: '#F1F4F9',\n"
                         "  hookHlBg: '#22D3EE',\n  hookHlText: '#22D3EE',")
        self.assertIn("hookHlText/hookSurface", got)
        self.assertTrue(got["hookHlText/hookSurface"]["pass"])

    def test_tokens_only_run_needs_a_brand(self):
        with self.assertRaises(SystemExit):
            mt.main([])
        self.assertEqual(mt.main(["--brand", "4"]), 0)


class SafeZoneCopyTest(unittest.TestCase):
    def test_python_and_remotion_use_the_same_box(self):
        text = (ROOT / "components/code/safeZone.ts").read_text()
        body = re.search(r"SAFE = \{(.*?)\}", text)[1]
        self.assertEqual({k: int(v) for k, v in re.findall(r"(\w+): (\d+)", body)}, mt.SAFE)


if __name__ == "__main__":
    unittest.main()
