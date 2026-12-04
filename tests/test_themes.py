"""components/code/themes: every theme has every Theme key, and Brand 4's text pairs are readable (brands/brand-4.md)."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEMES = ROOT / "components/code/themes"
BRANDS = (1, 2, 3, 4)

SMALL, LARGE = 4.5, 3.0
# (text, ground, minimum): small = body, labels, chips; large = headlines, big numbers, captions, kickers
BRAND4_PAIRS = [
    ("text", "bg", SMALL), ("text", "surface", SMALL),
    ("textDim", "bg", SMALL), ("textDim", "surface", SMALL),
    ("accent", "bg", SMALL), ("accent", "surface", SMALL),
    ("onAccent", "accent2", SMALL),          # chips and highlight blocks
    ("onAccent", "accent", LARGE),           # large bold type only
    ("onInk", "inkFill", SMALL), ("text", "termBg", SMALL),
    ("good", "bg", SMALL), ("good", "surface", SMALL), ("onGood", "good", SMALL),
    ("onPunch", "punchBg", SMALL), ("onPunch", "darkPanel", SMALL),
    ("dimOnPunch", "darkPanel", SMALL),
    ("dimOnPunch", "punchBg", LARGE),        # red-room kicker
    ("fadeOnPunch", "punchBg", LARGE),       # gone/left shapes on the red room (CustomerBurn)
    ("hookText", "hookSurface", LARGE), ("hookHlText", "hookHlBg", LARGE),
    ("gradientEnd", "bg", LARGE),
]


def luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a: str, b: str) -> float:
    lo, hi = sorted((luminance(a), luminance(b)))
    return (hi + 0.05) / (lo + 0.05)


def theme_keys() -> list[str]:
    src = (THEMES / "types.ts").read_text()
    body = src[src.index("export type Theme = {"):]
    body = body[:body.index("\n};")]
    return re.findall(r"^  (\w+)\??:", body, re.M)


def load_themes() -> dict[int, dict]:
    script = "const out = {};\n" + "".join(
        f"out[{n}] = (await import({json.dumps((THEMES / f'brand{n}.ts').as_uri())})).brand{n};\n" for n in BRANDS
    ) + "console.log(JSON.stringify(out));"
    run = subprocess.run(["node", "--import", (ROOT / "tests/fixtures/ts_hooks.mjs").as_uri(), "--input-type=module", "-e", script],
                         capture_output=True, text=True)
    if run.returncode:
        raise AssertionError(run.stderr)
    return {int(k): v for k, v in json.loads(run.stdout).items()}


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class Themes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = theme_keys()
        cls.themes = load_themes()

    def test_types_parsed(self):
        for key in ("bg", "hookStyle", "hookHlText", "good", "termBg", "accentFill"):
            self.assertIn(key, self.keys)

    def test_every_theme_has_every_key(self):
        for n, theme in self.themes.items():
            with self.subTest(brand=n):
                self.assertEqual(sorted(set(self.keys) - set(theme)), [], "missing keys")
                self.assertEqual(sorted(set(theme) - set(self.keys)), [], "keys not in Theme")

    def test_brand4_contrast_pairs(self):
        b4 = self.themes[4]
        low = [f"{a}/{b} {contrast(b4[a], b4[b]):.2f} < {need}" for a, b, need in BRAND4_PAIRS if contrast(b4[a], b4[b]) < need]
        self.assertEqual(low, [])

    def test_fade_on_punch_keeps_brands_1_to_3(self):
        for n in (1, 2, 3):
            self.assertEqual(self.themes[n]["fadeOnPunch"], self.themes[n]["textDim"])

    def test_hook_pairs_are_large_text_readable_in_every_brand(self):
        for n, t in self.themes.items():
            with self.subTest(brand=n):
                self.assertGreaterEqual(contrast(t["hookText"], t["hookSurface"]), LARGE)
                # Headline.tsx: a block when redroom or captionHl 'block'; else the accent is coloured text on the card
                block = t["hookStyle"] == "redroom" or t["captionHl"] == "block"
                self.assertGreaterEqual(contrast(t["hookHlText"], t["hookHlBg"] if block else t["hookSurface"]), LARGE)


if __name__ == "__main__":
    unittest.main()
