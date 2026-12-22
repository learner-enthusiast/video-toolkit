"""A Hindi twin gate refusal stops autopilot before any run: no repair, no waiver (pipeline/autopilot.md → Gotchas)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402
from tools import project_state as pst  # noqa: E402


class Structural(unittest.TestCase):
    def test_matches_gate_and_scope_refusals(self):
        for text in ("Hindi twin gate refused: English final approval missing",
                     "tools/twin/gate.py refused the run",
                     "Repair requires a driver change outside the permitted scope",
                     "edited files outside its scope (put back: none)"):
            self.assertTrue(ap.STRUCTURAL.search(text), text)

    def test_ordinary_failures_do_not_match(self):
        for text in ("batch failed twice: render", "A/V sync FAIL: 3 points off", "claude exited 1"):
            self.assertFalse(ap.STRUCTURAL.search(text), text)


class Preflight(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.proj = os.path.join(self.td.name, "demo")
        os.makedirs(os.path.join(self.proj, "work"))
        with open(os.path.join(self.proj, "log.md"), "w", encoding="utf-8") as f:
            f.write("# demo log\n")
        pst.save_state(self.proj, pst.default_state(self.proj))

    def test_non_twin_has_no_preflight(self):
        self.assertEqual(ap.twin_problems(self.proj, "cut"), [])

    def test_twin_stages_pick_h1_or_full_gate(self):
        state = pst.default_state(self.proj)
        state["twin_of"] = "english"
        pst.save_state(self.proj, state)
        with mock.patch("tools.twin.gate.problems", return_value=["no final"]) as gate:
            self.assertEqual(ap.twin_problems(self.proj, "cut"), ["no final"])
            self.assertTrue(gate.call_args.kwargs["h1"])
            ap.twin_problems(self.proj, "compose")
            self.assertFalse(gate.call_args.kwargs["h1"])
            ap.twin_problems(self.proj, "hindi-h2")
            self.assertFalse(gate.call_args.kwargs["h1"])


class NotWaived(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.proj = os.path.join(self.td.name, "demo")
        os.makedirs(os.path.join(self.proj, "work"))
        with open(os.path.join(self.proj, "log.md"), "w", encoding="utf-8") as f:
            f.write("# demo log\n")
        pst.save_state(self.proj, pst.default_state(self.proj))
        self.pilot = ap.Pilot(self.proj, None, dry=False)

    def test_no_repair_run_for_a_gate_refusal(self):
        self.assertFalse(self.pilot.repair({}, self.proj, "compose", "stage run", "Hindi twin gate refused: x"))

    def test_blocked_fails_instead_of_waiting_or_waiving(self):
        with mock.patch.object(self.pilot, "wait_reply", side_effect=AssertionError("must not wait")), \
                mock.patch.object(self.pilot, "fail", return_value=1) as fail, mock.patch.object(self.pilot, "flag"):
            rc = self.pilot.blocked({}, self.proj, "compose", "stage run", "Hindi twin gate refused: no final")
        self.assertEqual(rc, 1)
        fail.assert_called_once()

    def test_repair_that_gave_up_on_scope_is_not_waived(self):
        state = {"repairs": [{"stage": "compose", "ok": False, "line": "needs a driver change outside the permitted scope"}]}
        self.assertTrue(self.pilot.repair_gave_up_structurally(state, "compose"))
        self.assertFalse(self.pilot.repair_gave_up_structurally(state, "cut"))
        state["repairs"][0]["ok"] = True
        self.assertFalse(self.pilot.repair_gave_up_structurally(state, "compose"))


if __name__ == "__main__":
    unittest.main()


class TwinSkipsEnglishGates(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.proj = os.path.join(self.td.name, "demo-hi")
        os.makedirs(os.path.join(self.proj, "work"))
        with open(os.path.join(self.proj, "log.md"), "w", encoding="utf-8") as f:
            f.write("# demo log\n")
        state = pst.default_state(self.proj)
        state["twin_of"] = "demo"
        pst.save_state(self.proj, state)
        self.pilot = ap.Pilot(self.proj, None, dry=False)

    def test_is_twin(self):
        self.assertTrue(ap.is_twin(self.proj))

    def test_no_early_yield_refusals_for_a_twin(self):
        self.assertFalse(self.pilot.then_next_too_early(self.proj, "compose", "WAIT_BATCH", "jobs/r.batch --then-next"))
        self.assertFalse(self.pilot.builds_too_early(self.proj, "compose", "STAGE_DONE", ""))

    def test_storyboard_and_motion_gates_continue_for_a_twin(self):
        self.assertEqual(self.pilot.storyboard_gate({}, self.proj, "compose", [])[0], "continue")
        with mock.patch.object(self.pilot, "wait_reply", side_effect=AssertionError("must not wait")):
            self.assertEqual(self.pilot.gate({}, self.proj, "compose", "motion a b c")[0], "continue")
