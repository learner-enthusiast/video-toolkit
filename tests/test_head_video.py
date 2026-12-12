"""templates/remotion/HeadVideo.tsx: the talking head plays the cut at its speed k (autopilot issue #14)."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from tests.tool_fixtures import REPO
from tools.scaffold_remotion import scaffold

TEMPLATE = os.path.join(REPO, "templates", "remotion", "HeadVideo.tsx")
# the whatsapp-e2ee cut: 1.05x, a one-frame hold, then the next segment
TL = {"k": 1.05, "total": 400, "segments": [
    {"srcIn": 214, "srcOut": 322, "from": 0, "to": 103}, {"srcIn": 321, "srcOut": 322, "from": 103, "to": 104, "hold": True},
    {"srcIn": 400, "srcOut": 700, "from": 104, "to": 390}]}


class HeadVideoTest(unittest.TestCase):
    def test_source_frame_follows_k_holds_and_the_end_card(self):
        node = shutil.which("node")
        if not node or subprocess.run([node, "--experimental-strip-types", "-e", ""], capture_output=True).returncode:
            self.skipTest("node without TypeScript type stripping")
        with open(TEMPLATE) as f:
            src = f.read()
        fn = src[src.index("export const sourceFrameAt"):src.index("const full")]
        code = ("type HeadSegment = {srcIn: number; srcOut: number; from: number; to: number; hold?: boolean};\n"
                "type HeadTimeline = {k: number; total: number; segments: HeadSegment[]};\n"
                f"const TL: HeadTimeline = {json.dumps(TL)};\n" + fn +
                "console.log(JSON.stringify([0, 100, 103, 104, 200, 389, 395].map((f) => sourceFrameAt(f))));\n")
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "h.ts")
            with open(path, "w") as f:
                f.write(code)
            out = subprocess.run([node, "--experimental-strip-types", path], capture_output=True, text=True, check=True).stdout
        got = json.loads(out)
        self.assertAlmostEqual(got[1], 214 + 100 * 1.05)        # 1.05x, not 1x (1x drifted 5 frames)
        self.assertEqual(got[2:4], [321, 400])                   # the hold is frozen; the next cut starts at its srcIn
        self.assertAlmostEqual(got[4], 400 + 96 * 1.05)
        self.assertEqual(got[6], 699)                            # past the last cut: its out-point frame

    def test_scaffold_ships_it_and_the_component_uses_k(self):
        with open(TEMPLATE) as f:
            src = f.read()
        self.assertIn("playbackRate={tl.k}", src)
        with tempfile.TemporaryDirectory() as td:
            root = scaffold(os.path.join(td, "p"), "9:16")
            with open(os.path.join(root, "src", "lib", "HeadVideo.tsx")) as f:
                self.assertEqual(f.read(), src)


if __name__ == "__main__":
    unittest.main()
