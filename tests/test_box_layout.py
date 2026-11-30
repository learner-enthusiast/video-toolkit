"""The box layout maths (components/code/layout/box.ts, what useBox() returns) and the ⇕ lint."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "components" / "code"
CARD_LITERALS = re.compile(r"(?<![\w.#])(970|971|972|975)(?![\w.])")

SCRIPT = """
const L = await import(%s);
const F = await import(%s);
const full = L.boxFor('FULL'), split = L.boxFor('SPLIT'), wide = L.boxFor('FULL', {frames: F.FRAMES_16x9});
console.log(JSON.stringify({
  aspects: [L.aspectOf(972, 1240), L.aspectOf(900, 903), L.aspectOf(1728, 880), L.aspectOf(100, 115), L.aspectOf(100, 114)],
  full, split, wide, card: L.CARD_BOX, free: L.boxFor('FULL', {keepOut: null}), frames: F.FRAMES_9x16_TEXT, keep: F.CAPTION_KEEPOUT_9x16,
  areas: L.areas(full),
  fs: [L.fontSize(split, 20), L.fontSize(full, 20), L.fontSize(full, 40)],
  tallStack: L.stackRects(full, 2, {gap: 20}), squareStack: L.stackRects(split, 2, {gap: 20}), wideStack: L.stackRects(wide, 2, {gap: 28}),
  weighted: L.splitArea({x: 0, y: 0, w: 100, h: 300}, 2, 'column', 0, [2, 1]),
  gridTall: L.gridRects(full, 4, {minCol: 400, gap: 20}), gridWide: L.gridRects(wide, 4, {minCol: 400, gap: 20}),
  cols: [L.gridCols(972, 6, 300, 24), L.gridCols(200, 6, 300, 24), L.gridCols(2000, 2, 300, 24)],
  down: L.arrowBetween({x: 0, y: 0, w: 100, h: 50}, {x: 0, y: 100, w: 100, h: 50}, 0),
  right: L.arrowBetween({x: 0, y: 0, w: 50, h: 50}, {x: 100, y: 0, w: 50, h: 50}, 0),
  half: L.lerpRect({x: 0, y: 0, w: 10, h: 10}, {x: 10, y: 20, w: 30, h: 40}, 0.5),
  layout: [0, 89, 90, 200].map((f) => L.layoutAt(f, [{at: 0, state: 'SPLIT'}, {at: 90, state: 'FULL'}])),
}));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class BoxLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        script = SCRIPT % tuple(json.dumps((CODE / p).as_uri()) for p in ("layout/box.ts", "worlds/_base/framing.ts"))
        out = subprocess.run(["node", "--import", (ROOT / "tests/fixtures/ts_hooks.mjs").as_uri(), "--input-type=module", "-e", script],
                             capture_output=True, text=True)
        if out.returncode:
            raise AssertionError(out.stderr)
        cls.d = json.loads(out.stdout)

    def test_aspect_classes(self):
        self.assertEqual(self.d["aspects"], ["tall", "square", "wide", "tall", "square"])
        self.assertEqual([self.d[k]["aspect"] for k in ("full", "split", "wide", "card")], ["tall", "square", "wide", "square"])

    def test_boxes_come_from_framing(self):
        self.assertEqual(self.d["full"]["safe"], self.d["frames"]["FULL"]["safe"])
        self.assertEqual(self.d["split"]["safe"], self.d["frames"]["SPLIT"]["safe"])
        self.assertEqual([self.d["card"]["w"], self.d["card"]["textScale"]], [self.d["frames"]["SPLIT"]["view"]["w"], 1])
        self.assertGreater(self.d["full"]["textScale"], self.d["split"]["textScale"])

    def test_caption_band(self):
        keep, top = self.d["keep"], self.d["full"]["safe"]["y"]
        self.assertEqual(self.d["full"]["keepOut"], {"y": keep["y"] - top, "h": keep["h"]})
        for k in ("split", "wide", "free"):
            self.assertIsNone(self.d[k]["keepOut"])
        main, foot = self.d["areas"]["main"], self.d["areas"]["foot"]
        self.assertEqual(main["h"], keep["y"] - top)
        self.assertEqual(foot["y"], main["h"] + keep["h"])

    def test_type_scales_only_in_full(self):
        self.assertEqual(self.d["fs"], [20, 28, 50])

    def test_tall_stacks_down_square_and_wide_stack_across(self):
        a, b = self.d["tallStack"]
        self.assertEqual(a["x"], b["x"])
        self.assertEqual(b["y"], a["y"] + a["h"] + 20)
        self.assertLessEqual(b["y"] + b["h"], self.d["areas"]["main"]["h"] + 1e-6)
        for key in ("squareStack", "wideStack"):
            a, b = self.d[key]
            self.assertEqual(a["y"], b["y"])
            self.assertGreater(b["x"], a["x"])
        self.assertEqual([r["h"] for r in self.d["weighted"]], [200, 100])

    def test_grid_columns_follow_width(self):
        self.assertEqual(self.d["cols"], [3, 1, 2])
        self.assertEqual(len({r["x"] for r in self.d["gridTall"]}), 2)
        self.assertEqual(len({r["x"] for r in self.d["gridWide"]}), 4)

    def test_arrows_morph_and_layout_keys(self):
        self.assertEqual((self.d["down"]["x1"], self.d["down"]["x2"], self.d["down"]["y2"]), (50, 50, 100))
        self.assertEqual((self.d["right"]["y1"], self.d["right"]["x2"]), (25, 100))
        self.assertEqual(self.d["half"], {"x": 5, "y": 10, "w": 20, "h": 25})
        self.assertEqual([(k["now"], k["prev"]) for k in self.d["layout"]],
                         [("SPLIT", "SPLIT"), ("SPLIT", "SPLIT"), ("FULL", "SPLIT"), ("FULL", "SPLIT")])


LANES = """
const L = await import(%s);
const B = await import(%s);
const card = B.boxFor('SPLIT'), tall = B.boxFor('FULL');
const hit = (a, b) => Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) > 0.5 && Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) > 0.5;
const bad = [];
for (const [from, to] of [[card, tall], [tall, card]]) for (let i = 0; i <= 200; i++) {
  const r = L.lanesAt(from, to, i / 200, 5, 3, true);
  const a = [r.labelA, r.panel, r.note, ...r.cellsA], b = [r.labelB, r.retry, ...r.cellsB];
  if (a.some((x) => b.some((y) => hit(x, y)))) bad.push([from.state, i / 200]);
}
const ends = [L.lanesAt(card, tall, 0, 5, 3, true), L.lanesAt(card, tall, 1, 5, 3, true)];
console.log(JSON.stringify({bad, ends, want: [L.laneRects(card, 5, 3, true), L.laneRects(tall, 5, 3, true)]}));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class FlowLanesMorph(unittest.TestCase):
    def test_the_two_lanes_never_cross_in_either_direction(self):
        script = LANES % tuple(json.dumps((CODE / p).as_uri()) for p in ("FlowDiagram/lanes.ts", "layout/box.ts"))
        out = subprocess.run(["node", "--import", (ROOT / "tests/fixtures/ts_hooks.mjs").as_uri(), "--input-type=module", "-e", script],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        d = json.loads(out.stdout)
        self.assertEqual(d["bad"], [])
        self.assertEqual(d["ends"], d["want"])


def box_aware():
    """names marked ⇕ in the component index"""
    return sorted(set(re.findall(r"([A-Za-z0-9]+)(?: ✓)? ⇕", (ROOT / "components" / "index.md").read_text())))


class BoxAwareLint(unittest.TestCase):
    def test_marked_components_are_box_aware(self):
        names = box_aware()
        self.assertTrue({"CounterPair", "FlowDiagram", "OtpSpam", "StageStack"} <= set(names), names)
        for name in names:
            folder = next((p for p in (CODE / name, CODE / "worlds" / name) if p.is_dir()), None)
            self.assertIsNotNone(folder, f"{name} is marked ⇕ but has no code")
            sources = {p.name: p.read_text() for p in folder.glob("*.ts*")}
            self.assertTrue(any("layout/box" in s or "layout/Box" in s for s in sources.values()), f"{name} ⇕ never reads the box")
            for file, src in sources.items():
                for n, line in enumerate(src.splitlines(), 1):
                    self.assertIsNone(CARD_LITERALS.search(line), f"{name}/{file}:{n} hard-codes a card size: {line.strip()}")

    def test_lint_pattern(self):
        self.assertTrue(CARD_LITERALS.search("w = 972, y = 120"))
        self.assertTrue(CARD_LITERALS.search("height: 970}}"))
        self.assertFalse(CARD_LITERALS.search("const id = 'a972'; const x = 9720; const c = '#970'"))


if __name__ == "__main__":
    unittest.main()
