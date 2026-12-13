"""A CONTINUE is a stall only when the run changed no work file (uber-surge-pricing: a false CONTINUE-loop repair)."""
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402


class StallTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.p = self.td.name
        for d in ("work/remotion/src", "work/autopilot", "work/logs", "work/prompts", "work/remotion/node_modules/x"):
            os.makedirs(os.path.join(self.p, d))
        self.t0 = time.time() - 1   # files written below are newer than the run start

    def tearDown(self):
        self.td.cleanup()

    def touch(self, rel):
        with open(os.path.join(self.p, rel), "w") as f:
            f.write("x")

    def test_bookkeeping_alone_is_no_progress(self):
        for rel in ("log.md", "project-state.json", "work/autopilot/flags.md", "work/logs/a.log",
                    "work/prompts/p.md", "work/remotion/node_modules/x/a.js"):
            self.touch(rel)
        self.assertFalse(ap.Pilot.changed_since(self.p, self.t0))

    def test_a_scene_file_is_progress(self):
        self.touch("work/remotion/src/Scene.tsx")
        self.assertTrue(ap.Pilot.changed_since(self.p, self.t0))

    def test_older_files_are_no_progress(self):
        self.touch("work/remotion/src/Scene.tsx")
        self.assertFalse(ap.Pilot.changed_since(self.p, time.time() + 5))


if __name__ == "__main__":
    unittest.main()
