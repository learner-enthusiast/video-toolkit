"""The countdown and the comment line: nothing typed is lost or misread (pipeline/autopilot-screen.md)."""
import os
import pty
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot  # noqa: E402
import autopilot_ui as ui  # noqa: E402


class EditorTest(unittest.TestCase):
    def test_enter_sends(self):
        self.assertEqual(ui.Editor().feed("ok\n"), "ok")

    def test_backspace_and_arrows(self):
        self.assertEqual(ui.Editor().feed("okk\x7f\x1b[D\n"), "ok")

    def test_a_pasted_block_stays_one_comment(self):
        e = ui.Editor()
        self.assertIsNone(e.feed("\x1b[200~line one\nline two\x1b[201~"))
        self.assertEqual(e.feed("\n"), "line one\nline two")

    def test_a_paste_split_across_reads(self):
        e = ui.Editor()
        for part in ("\x1b[2", "00~a\n", "b\x1b[201", "~"):
            self.assertIsNone(e.feed(part))
        self.assertEqual(e.feed("\r"), "a\nb")

    def test_backslash_continues_the_comment(self):
        e = ui.Editor()
        self.assertIsNone(e.feed("first\\\n"))
        self.assertEqual(e.feed("second\n"), "first\nsecond")


class FormatTest(unittest.TestCase):
    def test_clock_and_duration(self):
        self.assertEqual([ui.clock(s) for s in (180, 0.2, 0, 3723)], ["03:00", "00:01", "00:00", "1:02:03"])
        self.assertEqual([ui.dur(s) for s in (9, 252, 3780)], ["9s", "4m 12s", "1h 03m"])

    def test_the_colour_follows_the_time_left(self):
        self.assertEqual([ui.urgency(s, 180) for s in (170, 60, 10)], ["ok", "retry", "fail"])

    def test_no_colour_codes_off_a_terminal(self):
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            self.assertNotIn("\033", ui.countdown(90, 180))


@unittest.skipIf(ui.termios is None, "needs a POSIX terminal")
class TerminalTest(unittest.TestCase):
    def setUp(self):
        self.master, slave = pty.openpty()
        self.stdin = os.fdopen(slave, "r")
        self.out = open(os.devnull, "w")
        self.td = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.td.name, "reply.txt")
        self.console = ui.Console()
        self.console.animate = True
        drain = threading.Thread(target=self.drain, daemon=True)   # echoed control codes must not fill the pty
        drain.start()

    def drain(self):
        try:
            while os.read(self.master, 4096):
                pass
        except OSError:
            pass

    def tearDown(self):
        self.stdin.close()
        self.out.close()
        os.close(self.master)
        self.td.cleanup()

    def ask(self, timeout, *typed):
        """typed: (seconds after the question, text)."""
        timers = [threading.Timer(at, os.write, (self.master, text.encode())) for at, text in typed]
        with mock.patch.object(sys, "stdin", self.stdin), mock.patch.object(sys, "stdout", self.out):
            for t in timers:
                t.start()
            got = ui.ask(timeout, self.path, self.console)
        for t in timers:
            t.join()
        return got

    def test_silence(self):
        self.assertEqual(self.ask(0.4), (None, "none"))

    def test_a_typed_comment(self):
        self.assertEqual(self.ask(3, (0.3, "make it shorter\n")), ("make it shorter", "typed"))

    def test_typing_restarts_the_countdown(self):
        got = self.ask(0.9, (0.3, "slow "), (0.9, "typist"), (1.5, "\n"))
        self.assertEqual(got, ("slow typist", "typed"))

    def test_option_1_is_ok(self):
        self.assertEqual(self.ask(3, (0.3, "1\n")), ("ok", "typed"))

    def test_option_2_stops_the_timer_until_the_comment_is_sent(self):
        got = self.ask(0.6, (0.3, "2\n"), (1.6, "move the logo"), (2.6, "\n"))
        self.assertEqual(got, ("move the logo", "typed"))

    def test_a_pasted_comment_after_2_keeps_all_its_lines(self):
        got = self.ask(0.6, (0.2, "2\n"), (1.2, "\x1b[200~fix the title\nand the logo\x1b[201~"), (1.6, "\n"))
        self.assertEqual(got, ("fix the title\nand the logo", "typed"))

    def test_a_paste_on_a_plain_terminal_keeps_all_its_lines(self):
        self.console.animate = False
        got = self.ask(3, (0.3, "fix the title\nand the logo\n"))
        self.assertEqual(got, ("fix the title\nand the logo", "typed"))

    def test_a_2_without_enter_stops_the_timer_too(self):
        got = self.ask(0.5, (0.2, "2"), (1.4, "slower\n"))
        self.assertEqual(got, ("slower", "typed"))

    def test_a_2_in_the_reply_file_holds_until_the_comment_is_written(self):
        def write(text):
            with open(self.path, "w") as f:
                f.write(text)
        timers = [threading.Timer(at, write, (text,)) for at, text in ((0.2, "2"), (1.6, "bigger title"))]
        for t in timers:
            t.start()
        self.assertEqual(self.ask(0.6), ("bigger title", "file"))

    def test_a_half_typed_comment_is_not_silence(self):
        self.assertEqual(self.ask(0.6, (0.2, "wait, the hoo")), ("wait, the hoo", "unsent"))

    def test_keys_pressed_before_the_question_are_dropped(self):
        os.write(self.master, b"ok\n")
        time.sleep(0.1)
        self.assertEqual(self.ask(0.4), (None, "none"))

    def test_the_reply_file(self):
        with open(self.path, "w") as f:
            f.write("ok\n")
        self.assertEqual(self.ask(1), ("ok", "file"))


class CommentFollowThroughTest(unittest.TestCase):
    """After a comment, the fix run's work and result are shown and kept."""

    def test_the_report_lists_what_changed(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "work"))
            pilot = autopilot.Pilot(td, None, dry=False)
            ap = {"decisions": [], "batches": {}, "done": []}
            with mock.patch("builtins.print"), mock.patch.object(autopilot.Pilot, "save", lambda *a: None):
                pilot.heard(ap, td, "cut", "the rough cut", "drop the second take", "re-cutting", fix=True)
                pilot.say("cut", "#001 Edit: EDL")
                with open(os.path.join(td, "work", "edl.json"), "w") as f:
                    f.write("{}")
                pilot.result = "Removed the second take.\nGATE rough_cut a.json a.mp4"
                pilot.comment_report(ap, "fix run finished")
            with open(os.path.join(pilot.dir, "comments.md"), encoding="utf-8") as f:
                report = f.read()
            with open(os.path.join(pilot.dir, "log.txt"), encoding="utf-8") as f:
                self.assertIn("🛠1 #001 Edit: EDL", f.read())
        for part in ("drop the second take", "edl.json", "Removed the second take."):
            self.assertIn(part, report)
        self.assertNotIn("GATE rough_cut", report)
        self.assertNotIn("applying", ap)


if __name__ == "__main__":
    unittest.main()
