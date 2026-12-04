"""Stills are tiled into labelled sheets for vision-qa."""
import os
import tempfile
import unittest

import cv2
import numpy as np

from tools.qa import stills_sheet


class SheetTest(unittest.TestCase):
    def test_seven_stills_make_two_sheets_without_upscaling(self):
        with tempfile.TemporaryDirectory() as td:
            paths = []
            for i in range(7):
                paths.append(os.path.join(td, f"B{i:02d}.png"))
                cv2.imwrite(paths[-1], np.full((1920, 1080, 3), 200, np.uint8))
            out = stills_sheet.sheets(paths, os.path.join(td, "sheets"))
            self.assertEqual(len(out), 2)
            self.assertEqual(cv2.imread(out[0]).shape, (2 * 996 + 8, 3 * 540 + 16, 3))
            self.assertEqual(cv2.imread(out[1]).shape, (996, 540, 3))
            small = os.path.join(td, "small.png")
            cv2.imwrite(small, np.full((100, 100, 3), 200, np.uint8))
            self.assertLess(stills_sheet.cell(small)[500, 270, 0], 100)       # still 100 px, not stretched


if __name__ == "__main__":
    unittest.main()
