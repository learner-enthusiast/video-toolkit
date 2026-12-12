"""A re-queued batch runs again: the driver never replays a finished run's exit code (pipeline/autopilot.md)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402


class _Proc:
    _pid = 90000

    def __init__(self, rc):
        _Proc._pid += 1
        self.pid, self.rc = _Proc._pid, rc

    def wait(self):
        return self.rc


class RequeueTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.td.name, "work", "jobs", "x.batch")
        os.makedirs(os.path.dirname(self.path))
        self.write("job a gpu echo 1\n")
        self.pilot = ap.Pilot(self.td.name, None, dry=True)
        self.state = {"batches": {}, "decisions": []}
        self.launched = []

    def tearDown(self):
        self.td.cleanup()

    def write(self, text):
        with open(self.path, "w") as f:
            f.write(text)

    def run_batch(self, rc):
        def popen(*a, **k):
            self.launched.append(rc)
            return _Proc(rc)
        report = mock.Mock(stdout="| job | state |", returncode=0)
        with mock.patch.object(ap.subprocess, "Popen", popen), mock.patch.object(ap.subprocess, "run", return_value=report):
            return self.pilot.batch(self.state, self.td.name, "compose", self.path, False)

    def test_an_edited_batch_runs_again(self):
        self.assertIn("finished", self.run_batch(0))
        self.write("job a gpu echo 2\n")
        self.assertIn("FAILED", self.run_batch(1))
        self.assertEqual(self.launched, [0, 1])

    def test_an_unchanged_batch_runs_again_after_a_failure(self):
        self.assertIn("FAILED", self.run_batch(1))
        ctx = self.run_batch(0)     # the stage fixed an input the batch reads; the batch file is the same
        self.assertEqual(self.launched, [1, 0])
        self.assertIn("finished", ctx)
        self.assertEqual(self.state["batches"][self.path]["rc"], 0)

    def test_a_batch_done_and_unchanged_is_not_run_twice(self):
        self.run_batch(0)
        self.assertIn("finished", self.run_batch(0))
        self.assertEqual(self.launched, [0])


if __name__ == "__main__":
    unittest.main()
