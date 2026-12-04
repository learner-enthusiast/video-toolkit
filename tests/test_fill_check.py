"""tools/qa/fill_check.py on synthetic 1080x1920 frames."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    from tools.qa import fill_check as F
except ImportError:  # pragma: no cover
    np = F = None

from tools.motion.motion_strip import beat_picks

ROOT = Path(__file__).resolve().parents[1]
INK = (26, 26, 26)


def page(*blocks, brand=1):
    """an empty brand page with its grid, plus solid blocks (x, y, w, h)"""
    colours = F.background_colours(brand)
    frame = np.empty((1920, 1080, 3), np.uint8)
    frame[:] = colours[0].astype(np.uint8)
    grid = colours[-1].astype(np.uint8)
    frame[::40] = grid
    frame[:, ::40] = grid
    for x, y, w, h in blocks:
        frame[y:y + h, x:x + w] = INK
    return frame


@unittest.skipUnless(F, "numpy is not installed")
class FillCheck(unittest.TestCase):
    def setUp(self):
        self.t = F.thresholds()
        self.bg = F.background_colours(1)

    def verdict(self, frame):
        return F.judge([{"f": 0, **F.measure(frame, self.bg, self.t)}], self.t)

    def test_empty_page_and_grid_are_background(self):
        for brand in (1, 2, 3, 4):
            m = F.measure(page(brand=brand), F.background_colours(brand), self.t)
            self.assertEqual((m["bbox"], m["area_frac"]), (None, 0.0), brand)

    def test_sparse_frame_is_flagged(self):
        reasons, worst = self.verdict(page((300, 600, 480, 300)))
        text = "; ".join(reasons)
        for part in ("height", "area", "empty band"):
            self.assertIn(part, text)
        self.assertLess(worst["height_frac"], 0.3)

    def test_full_frame_passes(self):
        reasons, worst = self.verdict(page((80, 220, 920, 880), (80, 1260, 920, 160)))
        self.assertEqual(reasons, [])
        self.assertGreater(worst["area_frac"], 0.8)

    def test_empty_band_is_flagged_even_when_tall_and_wide_enough(self):
        reasons, worst = self.verdict(page((80, 210, 920, 340), (80, 940, 920, 170)))
        self.assertEqual(len(reasons), 1, reasons)
        self.assertIn("empty band 390 px, y 550-939", reasons[0])
        self.assertGreater(worst["height_frac"], 0.6)

    def test_captions_in_the_band_do_not_count(self):
        m = F.measure(page((200, 1140, 680, 90)), self.bg, self.t)
        self.assertIsNone(m["bbox"])
        # the band is not empty space either: 100 px above it + 100 px below it is a 200 px run
        gap = F.measure(page((80, 200, 920, 820), (80, 1348, 920, 92)), self.bg, self.t)
        self.assertEqual(gap["empty_band_px"], 200)

    def test_white_card_counts_as_content(self):
        frame = page()
        frame[300:1000, 100:900] = (255, 255, 255)
        self.assertEqual(F.measure(frame, self.bg, self.t)["bbox"], [100, 300, 800, 700])

    def test_thresholds_are_tunable_and_typos_fail(self):
        self.assertEqual(F.thresholds({"min_area_frac": 0.1})["min_area_frac"], 0.1)
        with self.assertRaises(ValueError):
            F.thresholds({"min_area": 0.1})

    def test_config_matches_framing_ts(self):
        src = (ROOT / "components/code/worlds/_base/framing.ts").read_text()
        text = src.split("FRAMES_9x16_TEXT", 1)[1]
        safe = re.search(r"FULL: .*?safe: \{x: (\d+), y: (\d+), w: (\d+), h: (\d+)\}", text).groups()
        band = re.search(r"CAPTION_KEEPOUT_9x16 = \{y: (\d+), h: (\d+)\}", src).groups()
        self.assertEqual(list(map(int, safe)), [self.t["safe"][k] for k in "xywh"])
        self.assertEqual([{"y": int(band[0]), "h": int(band[1])}], self.t["ignore_bands"])

    def box(self, ident, y, h, kind="key", x=100, w=800, opacity=1):
        return {"kind": kind, "id": ident, "x": x, "y": y, "w": w, "h": h, "opacity": opacity}

    def boxes(self, by_frame, cues=()):
        return F.judge_boxes({"id": "B", "payoff_cues": list(cues)}, by_frame, self.t)

    def test_old_scaled_square_fails_the_caption_band(self):
        # the phone as measured in the old layout: the square card scene scaled x1.35 into FULL
        reasons, _ = self.boxes({42: [self.box("phone", 240, 1161, x=243, w=594)]})
        self.assertEqual(reasons, ["key content in the caption band: phone y 240-1401, 128 px in (f42)"])

    def test_content_beside_the_band_hidden_or_off_frame_passes(self):
        boxes = [self.box("above", 200, 920), self.box("below", 1248, 192), self.box("edge", 1000, 122),
                 self.box("faded", 1150, 50, opacity=0.1), self.box("offscreen", 1150, 50, x=1100)]
        self.assertEqual(self.boxes({10: boxes})[0], [])

    def test_payoff_must_be_in_view_at_its_cue(self):
        inside = self.box("bill", 1256, 184, kind="payoff", x=54, w=972)
        self.assertEqual(self.boxes({54: [inside]}, [54]), ([], {"payoff": "checked", "caption_band": "checked"}))
        cases = {"outside the camera view": [self.box("bill", 1700, 184, kind="payoff")],
                 "payoff not on screen": [self.box("bill", 1256, 184, kind="payoff", opacity=0)],
                 "no boxes": None}
        for needle, boxes in cases.items():
            with self.subTest(needle):
                self.assertIn(needle, "; ".join(self.boxes({54: boxes}, [54])[0]))

    def test_a_listed_payoff_never_passes_unmeasured(self):
        cfg = {"full_beats": [{"id": "B", "from": 0, "to": 60, "payoff_cues": [30]}]}
        report = {"beats": [{"id": "B", "reasons": [], "flagged": False}], "flagged": []}
        F.add_box_checks(report, cfg, None, self.t)
        self.assertEqual((report["box_checks"], report["flagged"]), ("not run", ["B"]))

    def test_box_frames_and_composition(self):
        beat = {"id": "B", "from": 0, "to": 100, "cues": [10], "payoff_cues": [70]}
        self.assertEqual(F.box_frames(beat, self.t), [22, 50, 70])
        self.assertEqual(F.beat_comp(beat, {"clips": [{"comp": "Main", "from": 0, "to": 200}]}), "Main")
        with self.assertRaises(ValueError):
            F.beat_comp(beat, {})

    def test_beat_picks(self):
        self.assertEqual(beat_picks(100, 200, [105, 190, 400], 12), [117, 150, 200])

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg is not installed")
    def test_cli_on_a_clip_reports_flags_and_unsampled_beats(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            raw = page((300, 600, 480, 300)).tobytes() * 30
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "30",
                            "-i", "-", "-vf", "scale=540:960", "-pix_fmt", "yuv420p", str(tmp / "a.mp4")], input=raw, check=True)
            cfg = {"clips": [{"name": "a", "from": 100}], "brand": 1,
                   "full_beats": [{"id": "B01", "from": 100, "to": 129, "cues": [104]}, {"id": "B09", "from": 900, "to": 960}]}
            (tmp / "motion.json").write_text(json.dumps(cfg))
            rc = F.main(["--config", str(tmp / "motion.json"), "--clips-dir", str(tmp), "--out", str(tmp / "fill.json"), "--strict"])
            report = json.loads((tmp / "fill.json").read_text())
            self.assertEqual(rc, 1)
            self.assertEqual(report["flagged"], ["B01", "B09"])
            self.assertEqual([s["f"] for s in report["beats"][0]["frames"]], [114, 116])
            self.assertIn("not sampled", report["beats"][1]["reasons"][0])


if __name__ == "__main__":
    unittest.main()
