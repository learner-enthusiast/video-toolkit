import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from tools import autopilot  # noqa: E402
from tools.captions import timeline_segments  # noqa: E402
from tools.cut import check_cut  # noqa: E402
from tools.qa import av_sync  # noqa: E402
from tests.tool_fixtures import py, write_json  # noqa: E402


def point(t, offset):
    return {"t": t, "picture": offset, "voice": 0.0, "voice_corr": 0.9, "offset": offset}


class VerdictTest(unittest.TestCase):
    def test_in_sync_passes_and_a_shifted_face_fails(self):
        good = [point(t, 1) for t in range(5, 100, 10)]
        self.assertTrue(av_sync.verdict(good, 100)[0])
        self.assertFalse(av_sync.verdict(good[:-1] + [point(95, 226)], 100)[0])

    def test_unmeasured_never_passes_except_a_faceless_clip(self):
        self.assertFalse(av_sync.verdict([], 100)[0])
        self.assertFalse(av_sync.verdict([point(t, 0) for t in range(1, 30, 3)], 100)[0])  # no middle / end
        self.assertTrue(av_sync.verdict([], 8, clip=True)[0])


class ConfirmedLagTest(unittest.TestCase):
    class Pic:
        def __init__(self, lags):
            self.lags = lags

        def lag(self, out, expect):
            return (self.lags[expect], 1.5) if expect in self.lags else None

    def test_a_lone_outlier_is_dropped_and_a_real_shift_stays(self):
        out = list(range(40))
        lone = self.Pic({11: 0, 14: 0, 20: -1, 23: 0})
        self.assertEqual(av_sync.confirmed_lag(lone, out, 17, -2, 40, 1.06), 0)
        real = self.Pic({11: -2, 14: -2, 20: -3, 23: -2})
        self.assertEqual(av_sync.confirmed_lag(real, out, 17, -2, 40, 1.06), -2)
        unread = self.Pic({11: 0, 14: 0})
        self.assertEqual(av_sync.confirmed_lag(unread, out, 17, -2, 40, 1.06), -2)


class EndHoldTest(unittest.TestCase):
    def test_a_declared_end_hold_is_not_measured_but_cannot_swallow_the_video(self):
        self.assertEqual(av_sync.measured_end(5130, 5076), 5076)
        self.assertEqual(av_sync.measured_end(5130, 5076, 5029), 5029)
        self.assertEqual(av_sync.measured_end(5130, 5076, 0), 4830)


class DimmedHeadTest(unittest.TestCase):
    def test_a_dimmed_head_matches_its_own_frame_not_a_flat_one(self):
        import numpy as np
        rng = np.random.default_rng(7)
        ref = rng.integers(0, 256, (6, 40, 30)).astype(np.uint8)
        ref[2] = 128 + rng.integers(-2, 3, (40, 30))   # a flat, low-contrast frame (head turned away, blur)
        dimmed = (ref[4].astype(np.float32) * 0.3 + 40).astype(np.uint8)   # the SPLIT inset: darker, flatter
        d = av_sync.distances(ref, dimmed, np.ones((40, 30), bool))
        self.assertEqual(int(d.argmin()), 4)


class TimelineSegmentsTest(unittest.TestCase):
    def test_a_hold_shifts_everything_after_it(self):
        segs, held = timeline_segments.segments([[0, 2], [3, 4]], [[30, 6]], 1.0)
        self.assertEqual(held, 96)
        self.assertEqual([(s["from"], s["to"], s.get("hold", False)) for s in segs],
                         [(0, 30, False), (30, 36, True), (36, 66, False), (66, 96, False)])
        self.assertEqual(segs[1]["srcIn"], 29)


class RenderCutTest(unittest.TestCase):
    def test_out_of_order_segments_are_refused(self):
        with tempfile.TemporaryDirectory() as td:
            write_json(os.path.join(td, "edl.json"), {"segments": [[2, 3], [0, 1]]})
            with self.assertRaises((subprocess.CalledProcessError, AssertionError)):
                py("cut/render_cut.py", "1.0", cwd=td)


class CheckCutTest(unittest.TestCase):
    def test_a_preview_without_its_held_frames_fails(self):
        with tempfile.TemporaryDirectory() as td:
            work = os.path.join(td, "work")
            os.makedirs(os.path.join(work, "audio"))
            write_json(os.path.join(work, "edl.json"), {"segments": [[0, 2]]})
            write_json(os.path.join(work, "holds.json"), {"holds_1x_frames": [], "speed": 1.0})
            video, voice = os.path.join(work, "cut.mp4"), os.path.join(work, "audio", "voice.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=64x64:r=30:d=2", "-f", "lavfi",
                            "-i", "sine=d=2", "-c:v", "mpeg4", "-c:a", "aac", video], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=2", voice], check=True)
            self.assertEqual(check_cut.check(work, "cut.mp4"), [])
            write_json(os.path.join(work, "holds.json"), {"holds_1x_frames": [[30, 9]], "speed": 1.0})
            self.assertTrue(check_cut.check(work, "cut.mp4"))


class AutopilotSyncTest(unittest.TestCase):
    def test_a_sync_failure_is_returned_as_a_fail(self):
        done = subprocess.CompletedProcess([], 1, stdout="A/V sync FAIL: x.mp4 · off\n", stderr="")
        with mock.patch.object(autopilot.subprocess, "run", return_value=done):
            self.assertEqual(autopilot.Pilot.sync_failures(None, "p"), ["A/V sync FAIL: x.mp4 · off"])


if __name__ == "__main__":
    unittest.main()
