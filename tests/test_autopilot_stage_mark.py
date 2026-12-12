"""The driver sets project-state.json's stage before each stage run, so the log hook books tokens to that stage."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402
from tools import project_state as pst  # noqa: E402


class MarkStageTest(unittest.TestCase):
    def test_each_stage_run_sets_the_state_stage(self):
        with tempfile.TemporaryDirectory() as td:
            pst.save_state(td, pst.default_state(td))
            pilot = ap.Pilot(td, None, dry=False)
            for stage, want in (("cut", "cut"), ("hindi-h1", "cut"), ("hindi-h2", "deliver")):
                pilot.mark_stage(td, stage)
                with open(pst.state_path(td)) as f:
                    st = json.load(f)
                self.assertEqual((st["stage"], st["status"]), (want, "in_progress"))


if __name__ == "__main__":
    unittest.main()
