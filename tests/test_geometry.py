"""tools/qa/geometry.py: the layout lint on marked rects."""
import unittest

from tools.qa import geometry as G


def box(ident, x, y, w, h, kind="chrome", parent=None, hug=False, opacity=1):
    return {"kind": kind, "id": ident, "parent": parent, "hug": hug, "x": x, "y": y, "w": w, "h": h, "opacity": opacity}


CARD = box("card", 54, 96, 972, 975)
HEAD = box("headline", 154, 288, 772, 220, parent="card", hug=True)
VISUAL = box("visual", 90, 532, 900, 500, parent="card")


class Geometry(unittest.TestCase):
    def test_a_clean_stack_passes(self):
        self.assertEqual(G.judge_geometry([CARD, HEAD, VISUAL, box("second", 90, 96, 900, 160, parent="card")]), [])

    def test_off_centre_in_the_frame(self):
        flags = G.judge_geometry([box("headline", 65, 288, 823, 200)])
        self.assertEqual(flags, ["off-centre: headline in the frame: left 65 px, right 192 px"])

    def test_off_centre_in_its_card_and_uneven_edges(self):
        flags = " | ".join(G.judge_geometry([CARD, box("a", 90, 140, 900, 200, parent="card"), box("b", 90, 380, 864, 200, parent="card")]))
        self.assertIn("off-centre: b in 'card': left 36 px, right 72 px", flags)
        self.assertIn("right edges differ in 'card'", flags)

    def test_a_row_is_judged_as_one(self):
        row = [box("a", 90, 500, 438, 200, parent="card"), box("b", 552, 500, 438, 200, parent="card")]
        self.assertEqual(G.judge_geometry([CARD, *row]), [])

    def test_bottom_gap_and_overlap(self):
        flags = " | ".join(G.judge_geometry([CARD, box("a", 90, 140, 900, 400, parent="card"), box("b", 90, 500, 900, 560, parent="card")]))
        self.assertIn("bottom gap: b leaves 11 px", flags)
        self.assertIn("overlap: a and b", flags)

    def test_a_slot_may_be_filled_but_not_spilled(self):
        slot = {**VISUAL, "slot": True}
        self.assertEqual(G.judge_geometry([CARD, slot, box("a", 90, 532, 900, 500, parent="visual")]), [])
        self.assertIn("bottom gap: a leaves -20 px", G.judge_geometry([CARD, slot, box("a", 90, 532, 900, 520, parent="visual")])[0])

    def test_rail_zone(self):
        self.assertEqual(G.judge_geometry([box("t", 100, 900, 915, 190, kind="key")]), [])
        self.assertIn("right rail", G.judge_geometry([box("t", 100, 1250, 860, 60, kind="payoff")])[0])

    def test_motion_is_not_judged(self):
        self.assertEqual(G.judge_geometry([box("headline", 0, 288, 500, 200, opacity=0.5)]), [])

    def test_beats_include_frame_zero_and_split_beats(self):
        cfg = {"clips": [{"name": "hook", "comp": "Main", "from": 0, "to": 150}], "geometry_beats": [{"id": "B02", "frames": [200]}]}
        beats = G.geometry_beats(cfg)
        self.assertEqual([(b["id"], b["frames"]) for b in beats], [("hook f0", [0]), ("B02", [200])])
        report = G.check_geometry(beats, lambda b: b["frames"], lambda b: "Main", {"Main:0": [box("headline", 65, 288, 823, 200)]})
        self.assertEqual(report["flagged"], ["hook f0"])
        self.assertFalse(report["beats"][1]["marked"])


if __name__ == "__main__":
    unittest.main()
