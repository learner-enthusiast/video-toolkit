"""components/code/layout/column.ts: headline fitting and top-down stacks (pure maths)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = """
const C = await import(%s);
const measure = (l) => l.length * 50;   // 50 px a character at 100 px
const card = {w: 900, h: 975};
const fit = (text, o = {}) => C.fitHeadline(text.split(' '), card, {measure, ...o});
const fails = (f) => { try { f(); return null; } catch (e) { return e.message; } };
console.log(JSON.stringify({
  balanced: fit('How AI voice agents reply in under 1 second'),
  author: fit('How AI voice agents reply in under 1 second', {prefer: ['How AI voice agents', 'reply in under 1 second']}),
  capped: fit('one two three four five six', {maxHeightShare: 0.2}),
  kept: fit('why does your wifi never die today', {keep: 'wifi never die'}),
  small: fails(() => fit('x'.repeat(80))),
  hook: fit('How AI voice agents reply in under 1 second', {keep: 'under 1 second'}),
  hookAuthor: fit('How AI voice agents reply in under 1 second', {keep: 'under 1 second', prefer: ['How AI voice agents', 'reply in under 1 second']}),
  accents: ['reply in under 1 second', 'How AI voice agents reply', 'voice agents reply in under']
    .map((keep) => fit('How AI voice agents reply in under 1 second', {keep})),
  longAccent: fails(() => fit('one two three four five six', {keep: 'one two three four', minPx: 100})),
  // autopilot issue #12: an 8-word hook with a one-word accent in a short HOOK zone: the height cap fails, not the accent
  hookZone: fails(() => C.fitHeadline('WHY YOUR CHATS STAY PRIVATE WHILE NOBODY ELSE READING'.split(' '), {w: 900, h: 400}, {measure, keep: 'READING'})),
  noHeight: fails(() => C.fitHeadline(['hi'], {w: 900, h: 150}, {measure})),
  missingAccent: fails(() => fit('How AI voice agents', {keep: 'under 1 second'})),
  col: C.column({x: 54, y: 288, w: 972, h: 783}, [{h: 300}, {}], {padX: 36}),
  hug: C.column({x: 54, y: 288, w: 972, h: 783}, [{h: 300, w: 700}, {grow: 2}, {}], {padX: 36}),
  full: fails(() => C.column({x: 0, y: 0, w: 100, h: 100}, [{h: 90}, {}])),
}));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class Column(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        script = SCRIPT % json.dumps((ROOT / "components/code/layout/column.ts").as_uri())
        out = subprocess.run(["node", "--import", (ROOT / "tests/fixtures/ts_hooks.mjs").as_uri(), "--input-type=module", "-e", script],
                             capture_output=True, text=True)
        if out.returncode:
            raise AssertionError(out.stderr)
        cls.d = json.loads(out.stdout)

    def test_balanced_split_is_chosen(self):
        fit = self.d["balanced"]
        self.assertTrue(fit["balanced"])
        lengths = [len(line) for line in fit["lines"]]
        self.assertLessEqual(max(lengths) / min(lengths), 1.35)
        self.assertLessEqual(fit["w"], 900)
        self.assertEqual(fit["w"] % 2, 0)

    def test_author_breaks_win_within_ten_percent(self):
        author, best = self.d["author"], self.d["balanced"]
        self.assertGreaterEqual(author["fontPx"], 0.9 * best["fontPx"])
        self.assertEqual(author["lines"], ["How AI voice agents", "reply in under 1 second"])

    def test_height_cap(self):
        self.assertLessEqual(self.d["capped"]["h"], 0.2 * 975 + 1)

    def test_kept_phrase_stays_on_one_line(self):
        self.assertTrue(any("wifi never die" in line for line in self.d["kept"]["lines"]))

    def test_too_long_is_an_error(self):
        self.assertIn("does not fit", self.d["small"])

    def test_hook_headline_splits_before_the_accent(self):
        self.assertTrue(self.d["hook"]["lines"][-1].endswith("under 1 second"), self.d["hook"]["lines"])
        self.assertEqual(self.d["hookAuthor"]["lines"], ["How AI voice agents", "reply in under 1 second"])

    def test_accent_is_never_split(self):
        for keep, fit in zip(["reply in under 1 second", "How AI voice agents reply", "voice agents reply in under"],
                             self.d["accents"]):
            with self.subTest(keep=keep):
                self.assertEqual(sum(keep in line for line in fit["lines"]), 1, fit["lines"])
                self.assertFalse(any(" " in line for line in fit["lines"]), "NBSP leaked into the lines")

    def test_accent_too_long_asks_for_a_shorter_one(self):
        self.assertIn("ask for a shorter accent phrase", self.d["longAccent"])
        self.assertIn("needs 900 px at 100 px", self.d["longAccent"])

    def test_failure_names_the_constraint_with_numbers(self):
        msg = self.d["hookZone"]
        self.assertNotIn("shorter accent", msg)
        self.assertIn("with or without the accent", msg)
        self.assertIn("the height cap", msg)
        self.assertIn("holds 1 line(s) of 62 px at 52 px", msg)
        self.assertIn("width: in 1 line(s)", msg)
        self.assertIn("height: text height", self.d["noHeight"])
        self.assertIn("holds 0 line(s)", self.d["noHeight"])
        self.assertIn("width:", self.d["small"])

    def test_accent_must_be_in_the_text(self):
        self.assertIn("is not in", self.d["missingAccent"])

    def test_column_shares_edges_and_keeps_the_bottom(self):
        top, rest = self.d["col"]
        self.assertEqual((top["x"], top["w"]), (rest["x"], rest["w"]))
        self.assertEqual((rest["x"], rest["w"]), (90, 900))
        self.assertEqual(rest["y"], 288 + 300 + 24)
        self.assertEqual(rest["y"] + rest["h"], 288 + 783 - 36)

    def test_hug_items_are_centred_and_flex_shares_by_grow(self):
        top, a, b = self.d["hug"]
        self.assertEqual(top["x"] + top["w"] / 2, 540)
        self.assertAlmostEqual(a["h"], 2 * b["h"])

    def test_no_room_is_an_error(self):
        self.assertIn("do not fit", self.d["full"])


if __name__ == "__main__":
    unittest.main()
