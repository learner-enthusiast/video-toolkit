"""A failure that needs the user is waived when they don't answer; only they stop a run (pipeline/autopilot-failures.md)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402
from tools import project_state as pst  # noqa: E402


class WaiveTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.proj = os.path.join(self.td.name, "demo")
        os.makedirs(self.proj)
        with open(os.path.join(self.proj, "log.md"), "w") as f:
            f.write("# demo log\n")
        pst.save_state(self.proj, pst.default_state(self.proj))
        self.pilot = ap.Pilot(self.proj, None, dry=False)
        self.pilot.notify = lambda *a: None
        self.pilot.stage_t0 = 0
        self.state = {"decisions": [], "batches": {}, "done": []}
        self.wait = mock.patch.object(ap, "GATE_WAIT", 0)   # silence; reply() restores the wait
        self.wait.start()

    def tearDown(self):
        self.wait.stop()
        self.td.cleanup()

    def blocked(self, accept=False):
        return self.pilot.blocked(self.state, self.proj, "deliver", "stage run", "it broke", accept=accept)

    def reply(self, text):
        self.wait.stop()
        self.wait = mock.patch.object(ap, "GATE_WAIT", 60)
        self.wait.start()
        os.makedirs(self.pilot.dir, exist_ok=True)
        with open(self.pilot.reply_file(), "w") as f:
            f.write(text)

    def flags(self):
        with open(os.path.join(self.proj, "work", "autopilot", "flags.md")) as f:
            return f.read()

    def test_silence_reruns_the_stage_and_flags_it(self):
        self.assertIsNone(self.blocked())
        self.assertEqual(self.state["pending"]["kind"], "continue")
        self.assertIn("- ! Deliver · stage run failed and was waived (no reply)", self.flags())

    def test_a_failed_check_is_deemed_passed(self):
        self.assertIsNone(self.blocked(accept=True))
        self.assertEqual(self.state["done"], ["deliver"])
        self.assertIsNone(self.state["pending"])

    def test_the_stage_is_skipped_after_the_waived_reruns(self):
        for _ in range(ap.WAIVE_MAX + 1):
            self.assertIsNone(self.blocked())
        self.assertEqual(self.state["skipped"], ["deliver"])
        self.assertEqual(self.state["done"], ["deliver"])
        self.assertIn("NOT completed", self.flags())

    def test_a_voice_gate_failure_is_retried_before_it_is_waived(self):
        fail = lambda: self.pilot.blocked(self.state, self.proj, "prep", "stage run", "voice-gate tone change")
        self.assertIsNone(fail())
        self.assertIn(ap.VOICE_RETRY, self.state["pending"]["arg"])
        self.assertNotIn("waived", self.state)
        self.assertIsNone(fail())
        self.assertIn(ap.WAIVED, self.state["pending"]["arg"])
        self.assertIn("was waived", self.flags())

    def test_stop_stops(self):
        self.reply("stop")
        self.assertEqual(self.blocked(), 1)
        self.assertEqual(self.state["done"], [])

    def test_a_note_is_a_fix_run(self):
        self.reply("the end card is wrong")
        self.assertIsNone(self.blocked(accept=True))
        self.assertEqual(self.state["pending"]["kind"], "fix")
        self.assertIn("end card", self.state["pending"]["arg"])
        self.assertEqual(self.state["done"], [])

    def test_final_qa_failed_reads_the_latest_line(self):
        self.assertFalse(ap.Pilot.final_qa_failed(self.proj))
        pst.append_log_line(self.proj, "**Final QA:** fail")
        self.assertTrue(ap.Pilot.final_qa_failed(self.proj))
        pst.append_log_line(self.proj, "**Final QA:** pass (waived by autopilot; see flags)")
        self.assertFalse(ap.Pilot.final_qa_failed(self.proj))

    def test_a_run_where_everything_fails_still_finishes(self):
        self.pilot.run_claude = lambda *a, **k: ("FAIL", "no input")
        self.pilot.repair = lambda *a, **k: False
        self.pilot.prep_py = lambda project: (1, "broke")
        self.pilot.ticker = lambda: None
        self.assertEqual(self.pilot.run(), 0)
        st = pst.load_state(self.proj)["autopilot"]
        stages = [stage for _, stage in ap.plan(self.proj)]
        self.assertEqual(st["done"], stages)
        self.assertEqual(st["skipped"], stages)
        with open(os.path.join(self.pilot.dir, "summary.md")) as f:
            self.assertIn("**Skipped, not completed:**", f.read())

    def test_a_failed_final_qa_is_logged_passed_and_the_run_goes_on(self):
        runs = []

        def run(project, stage, prompt, repair=False):
            runs.append(stage)
            if stage == "deliver":
                pst.append_log_line(self.proj, "**Final QA:** fail")
            return "STAGE_DONE", ""
        pst.append_log_line(self.proj, "**Approval:** storyboard=approved")
        self.pilot.run_claude = run
        self.pilot.prep_py = lambda project: (0, "")
        self.pilot.sync_failures = lambda project: []
        self.pilot.ticker = lambda: None
        self.assertEqual(self.pilot.run(), 0)
        self.assertEqual(runs.count("deliver"), 2)   # retried once before it was waived
        self.assertFalse(ap.Pilot.final_qa_failed(self.proj))
        self.assertIn("final QA failed and was deemed passed", self.flags())


if __name__ == "__main__":
    unittest.main()
