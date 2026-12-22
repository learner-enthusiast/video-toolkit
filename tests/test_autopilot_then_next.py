"""--then-next ends Compose, so it is refused until GATE motion is approved (pipeline/autopilot.md → Gotchas)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402
from tools import project_state as pst  # noqa: E402


class ThenNext(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.proj = os.path.join(self.td.name, "demo")
        os.makedirs(os.path.join(self.proj, "work"))
        with open(os.path.join(self.proj, "log.md"), "w", encoding="utf-8") as f:
            f.write("# demo log\n")
        pst.save_state(self.proj, pst.default_state(self.proj))
        self.pilot = ap.Pilot(self.proj, None, dry=False)
        self.addCleanup(self.td.cleanup)

    def test_refused_before_motion_gate(self):
        self.assertTrue(self.pilot.then_next_too_early(self.proj, "compose", "WAIT_BATCH", "jobs/qa.batch --then-next"))

    def test_plain_batch_and_other_stages_pass(self):
        self.assertFalse(self.pilot.then_next_too_early(self.proj, "compose", "WAIT_BATCH", "jobs/qa.batch"))
        self.assertFalse(self.pilot.then_next_too_early(self.proj, "cut", "WAIT_BATCH", "jobs/x.batch --then-next"))

    def test_allowed_after_motion_approval(self):
        self.pilot.approve(self.proj, "stills", "test")
        self.assertFalse(self.pilot.then_next_too_early(self.proj, "compose", "WAIT_BATCH", "jobs/render.batch --then-next"))


if __name__ == "__main__":
    unittest.main()
