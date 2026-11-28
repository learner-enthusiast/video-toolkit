import json
import os
import shutil
import subprocess
import tempfile
import unittest

from tools.motion.motion_strip import ffmpeg_filter, main, parse_windows, sheet_count, windows_from_config

CFG = {
    "clips": [{"name": "hook", "comp": "Main", "from": 90, "to": 250, "strips": [{"name": "B01 > B02", "from": 100, "to": 130}]}],
    "transitions": [{"name": "t1", "from": 10, "to": 40}],
}


class WindowsTest(unittest.TestCase):
    def test_parse_windows(self):
        self.assertEqual(parse_windows("1-4, 9-9"), [("f1-4", 1, 4), ("f9-9", 9, 9)])
        for bad in ("4-1", "x", "3"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_windows(bad)

    def test_clip_windows_are_offset_by_the_clip_start(self):
        self.assertEqual(windows_from_config(CFG, "hook"), ([("B01 > B02", 100, 130)], 90))
        self.assertEqual(windows_from_config(CFG, None), ([("t1", 10, 40)], 0))

    def test_unknown_clip_and_empty_windows_fail(self):
        with self.assertRaises(ValueError):
            windows_from_config(CFG, "nope")
        with self.assertRaises(ValueError):
            windows_from_config({"clips": []}, None)

    def test_sheet_count_and_select_use_local_frames(self):
        self.assertEqual(sheet_count(100, 130, 3), 1)
        self.assertEqual(sheet_count(0, 72, 3), 2)  # 25 frames, 24 per sheet
        self.assertIn("between(n\\,10\\,40)", ffmpeg_filter(100, 130, 90, 3, 30))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class RenderTest(unittest.TestCase):
    def test_strips_are_written_and_a_window_outside_the_video_fails(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "v.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=540x960:rate=30:duration=3",
                            "-c:v", "mpeg4", video], check=True)
            cfg = os.path.join(td, "motion.json")
            with open(cfg, "w") as f:
                json.dump({"transitions": [{"name": "whole", "from": 0, "to": 89}]}, f)
            out = os.path.join(td, "s")
            self.assertEqual(main([video, "--config", cfg, "--out", out]), 0)
            self.assertEqual(sorted(os.listdir(out)), ["whole_01.jpg", "whole_02.jpg"])
            self.assertEqual(main([video, "--windows", "80-200", "--out", out]), 1)


if __name__ == "__main__":
    unittest.main()
