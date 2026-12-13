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

    def test_hindi_number_words(self):
        # uber-surge-pricing-hi B03: "eleven" in the script, "gyara" in the romanized cut
        self.same("Raat ke eleven baje.", "raat ke gyara baje", "raat ke 11 baje")
        self.assertEqual(sm.normalise("do teen bees"), ["do", "teen", "bees"])   # English words stay words

    def test_romanized_fold_is_twin_only(self):
        script, heard = "Surge hyperlocal hai.", "uber shehar search hyper lokal hai isliye"
        self.assertLess(sm.match([("B06", script)], heard.split())["lines"][0]["score"], sm.LINE_MIN)
        sm.ROMANIZED = True
        try:
            self.assertGreaterEqual(sm.match([("B06", script)], heard.split())["lines"][0]["score"], sm.LINE_MIN)
        finally:
            sm.ROMANIZED = False

    def test_a_short_line_finds_its_misheard_first_words(self):
        # zoom 01 B10: the window must reach back to "zoom", not settle on "server its"
        lines = [("B09", "WhatsApp's server sends a copy to everyone."), ("B10", "Zoom has the same kind of server.")]
        heard = "whatsapps servers send the copy to everyone zoom has the same kind of server its called".split()
        self.assertEqual(sm.match(lines, heard)["lines"][1]["score"], 1.0)

    def test_words_are_untouched(self):
        self.assertEqual(sm.normalise("Reversing that is practically impossible."),
                         ["reversing", "that", "is", "practically", "impossible"])


if __name__ == "__main__":
    unittest.main()
