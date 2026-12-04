"""Before/after still diff: real changes counted, raster noise ignored, opaque RGBA not blind."""
import os
import tempfile
import unittest

import cv2
import numpy as np

from tools.qa import still_diff


def _png(path, img):
    cv2.imwrite(path, img)


class StillDiffTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.a, self.b = os.path.join(self.td.name, "a"), os.path.join(self.td.name, "b")
        os.makedirs(self.a)
        os.makedirs(self.b)
        self.base = np.full((60, 80, 4), 200, np.uint8)
        self.base[..., 3] = 255  # opaque RGBA: PIL getbbox on the difference would see nothing

    def tearDown(self):
        self.td.cleanup()

    def test_identical_is_clean(self):
        _png(os.path.join(self.a, "X.png"), self.base)
        _png(os.path.join(self.b, "X.png"), self.base)
        self.assertEqual(still_diff.main([self.a, self.b]), 0)

    def test_opaque_colour_change_is_caught_with_bbox(self):
        after = self.base.copy()
        after[10:20, 30:40, :3] = 0
        _png(os.path.join(self.a, "X.png"), self.base)
        _png(os.path.join(self.b, "X.png"), after)
        r = still_diff.diff(os.path.join(self.a, "X.png"), os.path.join(self.b, "X.png"))
        self.assertEqual(r["changed"], 100)
        self.assertEqual(r["bbox"], (30, 10, 40, 20))
        self.assertEqual(still_diff.main([self.a, self.b]), 1)

    def test_noise_within_tolerance_passes(self):
        after = self.base.copy()
        after[0:5, 0:5, :3] += 7
        _png(os.path.join(self.a, "X.png"), self.base)
        _png(os.path.join(self.b, "X.png"), after)
        r = still_diff.diff(os.path.join(self.a, "X.png"), os.path.join(self.b, "X.png"))
        self.assertEqual((r["changed"], r["noise"], r["max"]), (0, 25, 7))
        self.assertEqual(still_diff.main([self.a, self.b]), 0)
        self.assertEqual(still_diff.main([self.a, self.b, "--tol", "6"]), 1)

    def test_missing_or_resized_after_fails(self):
        _png(os.path.join(self.a, "X.png"), self.base)
        _png(os.path.join(self.a, "Y.png"), self.base)
        _png(os.path.join(self.b, "Y.png"), self.base[:30])
        rows = dict(still_diff.compare(self.a, self.b))
        self.assertIsNone(rows["X.png"])
        self.assertEqual(rows["Y.png"]["changed"], -1)
        self.assertEqual(still_diff.main([self.a, self.b]), 1)


if __name__ == "__main__":
    unittest.main()
