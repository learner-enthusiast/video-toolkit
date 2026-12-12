"""The rough-cut gate compares numbers however they were written or heard (whatsapp-e2ee: B08 Curve25519, B16)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from tools.qa import script_match as sm  # noqa: E402


class NumberTest(unittest.TestCase):
    def same(self, *texts):
        first = sm.normalise(texts[0])
        for t in texts[1:]:
            self.assertEqual(sm.normalise(t), first, t)

    def test_readings_of_one_number_match(self):
        self.same("on an elliptic curve, Curve25519,", "on an elliptic curve curve twenty five thousand five hundred nineteen")
        self.same("since April twenty sixteen.", "since April 2016", "since april two thousand sixteen")
        self.same("AES-256", "AES two fifty six", "AES two hundred and fifty six", "AES 256")
        self.same("seventy-seven digits", "77 digits")
        self.same("nineteen eighty four", "1984")

    def test_whatsapp_b08_scores_as_said(self):
        script = "WhatsApp does this on an elliptic curve, Curve25519, with numbers seventy-seven digits long."
        heard = ("whatsapp does this on an elliptical curve curve twenty five thousand five hundred nineteen "
                 "with numbers seventy seven digits long")
        self.assertGreaterEqual(sm.ratio(sm.normalise(script), sm.normalise(heard)), sm.LINE_MIN)

    def test_words_are_untouched(self):
        self.assertEqual(sm.normalise("Reversing that is practically impossible."),
                         ["reversing", "that", "is", "practically", "impossible"])


if __name__ == "__main__":
    unittest.main()
