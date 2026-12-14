"""Before H2 the driver asks for a final approval of the English video (auto-OK without a reply) (pipeline/autopilot.md → Gates)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402
from tools import project_state as pst  # noqa: E402


class FinalGateTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.proj = os.path.join(self.td.name, "demo")
        os.makedirs(os.path.join(self.proj, "out"))
        open(os.path.join(self.proj, "out", "demo_9x16.mp4"), "w").close()
        with open(os.path.join(self.proj, "log.md"), "w") as f:
            f.write("# demo log\n\n**Final QA:** pass\n")
        pst.save_state(self.proj, pst.default_state(self.proj))
        self.pilot = ap.Pilot(self.proj, None, dry=False)
        self.pilot.notify = lambda *a: None
        self.state = {"decisions": [], "batches": {}}

    def tearDown(self):
        self.td.cleanup()

    def reply(self, text):
        os.makedirs(self.pilot.dir, exist_ok=True)
        with open(self.pilot.reply_file(), "w") as f:
            f.write(text)

    def test_ok_records_my_final_approval(self):
        self.reply("ok")
        self.assertIsNone(self.pilot.final_gate(self.state, "hindi-h2"))
        self.assertTrue(pst.authoritative_approvals(self.proj)["approvals"]["final"]["approved"])

    def test_a_note_queues_a_fix_run_on_the_english_video(self):
        self.reply("2\nthe end card is wrong")
        self.state["done"] = ["prep", "cut", "compose", "deliver", "hindi-h1"]
        self.assertEqual(self.pilot.final_gate(self.state, "hindi-h2"), "")
        self.assertNotIn("deliver", self.state["done"])
        self.assertIn("end card", self.state["pending"]["arg"])
        self.assertFalse(pst.authoritative_approvals(self.proj)["approvals"]["final"]["approved"])

    def test_stop_still_stops_it(self):
        self.reply("stop")
        self.assertIn("refused", self.pilot.final_gate(self.state, "hindi-h2"))

    def test_option_1_is_ok(self):
        self.reply("1")
        self.assertIsNone(self.pilot.final_gate(self.state, "hindi-h2"))
        self.assertTrue(pst.authoritative_approvals(self.proj)["approvals"]["final"]["approved"])

    def test_no_reply_approves_and_flags_it(self):
        with mock.patch.object(ap, "GATE_WAIT", 0):
            self.assertIsNone(self.pilot.final_gate(self.state, "hindi-h2"))
        self.assertTrue(pst.authoritative_approvals(self.proj)["approvals"]["final"]["approved"])
        with open(os.path.join(self.proj, "work", "autopilot", "flags.md")) as f:
            self.assertTrue(f.read().startswith("- ! English final approved unwatched"))

    def test_already_approved_never_waits(self):
        with open(os.path.join(self.proj, "log.md"), "a") as f:
            f.write("**Approval:** final=approved\n")
        self.assertIsNone(self.pilot.final_gate(self.state, "hindi-h2"))


if __name__ == "__main__":
    unittest.main()
