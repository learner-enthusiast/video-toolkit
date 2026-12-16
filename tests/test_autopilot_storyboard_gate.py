"""The storyboard gate: no auto-OK, only my reply approves, and Compose cannot build before it (pipeline/autopilot.md → Gates)."""
import os
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402
import autopilot_ui as ui  # noqa: E402
from tools import project_state as pst  # noqa: E402

STORYBOARD = "# Storyboard\n\n## Review\nThe idea: one diagram.\nB01 · FULL · a PDF is cut · shows chunking · animated\n\n## Table\n| B01 |\n"
ARG = "storyboard work/storyboard.md"


class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.proj = os.path.join(self.td.name, "demo")
        os.makedirs(os.path.join(self.proj, "work"))
        self.write("work/storyboard.md", STORYBOARD)
        self.write("log.md", "# demo log\n")
        pst.save_state(self.proj, pst.default_state(self.proj))
        self.pilot = ap.Pilot(self.proj, None, dry=False)
        self.notes = []
        self.pilot.notify = lambda title, body: self.notes.append((title, body))
        self.state = {"decisions": [], "batches": {}}
        self.cfg = {"timeout_s": None, "renotify_s": 1800}
        patcher = mock.patch.object(ap, "storyboard_config", lambda: self.cfg)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        self.td.cleanup()

    def write(self, name, text):
        path = os.path.join(self.proj, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def log(self):
        with open(os.path.join(self.proj, "log.md"), encoding="utf-8") as f:
            return f.read()

    def reply(self, text):
        self.write("work/autopilot/reply.txt", text)

    def gate(self, stage="compose"):
        return self.pilot.gate(self.state, self.proj, stage, ARG)


class GateTest(Base):
    def test_no_reply_never_approves(self):
        self.cfg = {"timeout_s": 0, "renotify_s": 1800}
        self.assertEqual(self.gate()[0], "stop")
        self.assertFalse(self.pilot.storyboard_approved(self.proj))
        self.assertNotIn("auto-approved", self.log())

    def test_default_config_waits_forever(self):
        mock.patch.stopall()
        self.assertEqual(ap.storyboard_config(), {"timeout_s": None, "renotify_s": 1800})

    def test_it_waits_and_reminds_until_the_reply_comes(self):
        self.cfg = {"timeout_s": None, "renotify_s": 0.5}
        timer = threading.Timer(2.5, self.reply, ["ok"])
        timer.start()
        self.addCleanup(timer.cancel)
        self.assertEqual(self.gate()[0], "continue")
        self.assertTrue(any("Still waiting" in body for _, body in self.notes))

    def test_the_notification_shows_the_review(self):
        self.reply("ok")
        self.gate()
        self.assertIn("a PDF is cut", self.notes[0][1])
        self.assertNotIn("| B01 |", self.notes[0][1])

    def test_ok_records_the_approval(self):
        self.reply("ok")
        self.assertEqual(self.gate()[0], "continue")
        self.assertIn("**Approval:** storyboard=approved", self.log())

    def test_a_comment_starts_a_revision_run_then_the_gate_again(self):
        self.reply("2\nB05: option 2")
        result, ctx = self.gate()
        self.assertEqual(result, "fix")
        for needle in ("B05: option 2", "Revision mode", "GATE storyboard"):
            self.assertIn(needle, ctx)
        self.assertIn("**Storyboard round 1:** B05: option 2", self.log())
        self.assertFalse(self.pilot.storyboard_approved(self.proj))
        self.reply("1")
        self.assertEqual(self.gate()[0], "continue")
        self.assertTrue(self.pilot.storyboard_approved(self.proj))

    def test_stop_stops(self):
        self.reply("stop")
        self.assertEqual(self.gate()[0], "stop")
        self.assertFalse(self.pilot.storyboard_approved(self.proj))

    def test_the_hindi_twin_has_no_gate(self):
        self.assertEqual(self.gate("hindi-h2")[0], "continue")
        self.assertEqual(self.notes, [])

    def test_a_storyboard_without_a_review_is_sent_back_once(self):
        self.write("work/storyboard.md", "# Storyboard\n| B01 |\n")
        self.assertEqual(self.gate()[0], "fix")
        self.reply("ok")
        self.assertEqual(self.gate()[0], "continue")


class EarlyYieldTest(Base):
    def early(self, status, arg="", stage="compose"):
        return self.pilot.builds_too_early(self.proj, stage, status, arg)

    def test_nothing_that_builds_passes_before_the_approval(self):
        self.write("work/jobs/final.sh", "run enc 'bash tools/jobs/render_chain.sh Main'\n")
        self.write("work/jobs/stills.sh", "npx remotion still Main out.png\n")
        self.assertTrue(self.early("STAGE_DONE"))
        self.assertTrue(self.early("GATE", "motion a.mp4 b.mp4 c.mp4"))
        self.assertTrue(self.early("WAIT_BATCH", "jobs/setup.sh --then-next"))
        self.assertTrue(self.early("WAIT_BATCH", "jobs/final.sh"))
        self.assertTrue(self.early("WAIT_BATCH", "jobs/stills.sh"))

    def test_setup_work_and_the_gate_itself_pass(self):
        self.write("work/jobs/setup.sh", "# render later\nrun net 'cd remotion && npm i'\n")
        self.assertFalse(self.early("WAIT_BATCH", "jobs/setup.sh"))
        self.assertFalse(self.early("GATE", ARG))
        self.assertFalse(self.early("CONTINUE"))
        self.assertFalse(self.early("STAGE_DONE", stage="cut"))

    def test_after_the_approval_everything_passes(self):
        self.pilot.approve(self.proj, "storyboard", "test")
        self.assertFalse(self.early("GATE", "motion a.mp4"))
        self.assertFalse(self.early("STAGE_DONE"))


class RunLoopTest(Base):
    """The whole loop with a scripted claude: Compose tries to skip ahead, is refused, asks, then builds."""

    def test_compose_cannot_reach_done_before_the_approval(self):
        yields = [("STAGE_DONE", ""), ("GATE", ARG), ("STAGE_DONE", "")]
        prompts = []

        def run_claude(project, stage, prompt, **kw):
            prompts.append(prompt)
            status = yields.pop(0)
            if status[0] == "GATE":
                self.reply("ok")
            return status

        self.state.update(done=["prep", "cut", "deliver"], pending=None, git_start={"clean": False, "branch": "x"})
        with mock.patch.object(ap, "plan", lambda p: [(self.proj, "compose")]), \
                mock.patch.object(self.pilot, "load", lambda: self.state), \
                mock.patch.object(self.pilot, "run_claude", run_claude), \
                mock.patch.object(self.pilot, "ticker", lambda: None):
            self.state["done"] = []
            self.assertEqual(self.pilot.run(), 0)
        self.assertEqual(yields, [])
        self.assertIn("refused", prompts[1])
        self.assertIn("approved", prompts[2])
        self.assertTrue(self.pilot.storyboard_approved(self.proj))


class AskTest(unittest.TestCase):
    def test_no_timer_means_no_expiry(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "reply.txt")
            calls, deadlines = [], []

            def remind():
                calls.append(1)
                if len(calls) == 2:
                    with open(path, "w") as f:
                        f.write("ok")

            with mock.patch.object(sys, "stdin", None):
                got = ui.ask(None, path, ui.Console(), deadlines.append, (0.5, remind))
            self.assertEqual(got, ("ok", "file"))
            self.assertEqual(deadlines, [None])


if __name__ == "__main__":
    unittest.main()
