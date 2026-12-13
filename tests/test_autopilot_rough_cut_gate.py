"""Rough-cut gate: a passing script match goes on at once; a failing one auto-approves without a reply
(pipeline/autopilot.md → Gates)."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402


class RoughCutGateTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.proj = os.path.join(self.td.name, "demo")
        os.makedirs(self.proj)
        self.pilot = ap.Pilot(self.proj, None, dry=False)
        self.pilot.notify = lambda *a: None
        self.pilot.cut_failure = lambda project: None
        self.approvals = []
        self.pilot.approve = lambda project, key, note: self.approvals.append((key, note))
        self.state = {"decisions": [], "batches": {}}
        self.flags = os.path.join(self.proj, "work", "autopilot", "flags.md")

    def tearDown(self):
        self.td.cleanup()

    def gate(self, code, line):
        done = subprocess.CompletedProcess([], code, stdout=line + "\n", stderr="")
        with mock.patch.object(ap.subprocess, "run", return_value=done):
            return self.pilot.gate(self.state, self.proj, "cut", "GATE rough_cut t.json cut.mp4".split(" ", 1)[1])

    def reply(self, text):
        os.makedirs(self.pilot.dir, exist_ok=True)
        with open(self.pilot.reply_file(), "w") as f:
            f.write(text)

    def test_a_pass_never_waits(self):
        self.pilot.wait_reply = lambda *a: self.fail("waited on a passing match")
        self.assertEqual(self.gate(0, "script_match: PASS match 0.97")[0], "done")
        self.assertEqual(self.approvals, [("rough_cut", "auto-approved (match 0.97)")])

    def test_a_fail_with_no_reply_is_approved_and_flagged(self):
        with mock.patch.object(ap, "GATE_WAIT", 0):
            self.assertEqual(self.gate(1, "script_match: FAIL match 0.85")[0], "done")
        self.assertEqual(self.approvals[0][0], "rough_cut")
        self.assertIn("timeout", self.approvals[0][1])
        with open(self.flags) as f:
            self.assertIn("- ! rough cut auto-approved", f.read())

    def test_a_change_note_still_starts_a_fix_run(self):
        self.reply("cut the second take")
        kind, context = self.gate(1, "script_match: FAIL match 0.85")
        self.assertEqual(kind, "fix")
        self.assertIn("cut the second take", context)
        self.assertEqual(self.approvals, [])


if __name__ == "__main__":
    unittest.main()
