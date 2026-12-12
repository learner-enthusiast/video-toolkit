"""--detach starts the driver in its own session and a second driver for the same project is refused."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402


class DetachTest(unittest.TestCase):
    def test_detach_relaunches_in_a_new_session_without_the_flag(self):
        with tempfile.TemporaryDirectory() as td:
            proj = os.path.join(td, "demo")
            os.makedirs(proj)
            with mock.patch.object(ap, "running_drivers", return_value=[]), \
                    mock.patch.object(ap.subprocess, "Popen") as popen:
                popen.return_value.pid = 4242
                self.assertEqual(ap.main([proj, "--detach"]), 0)
            args, kw = popen.call_args
            self.assertNotIn("--detach", args[0])
            self.assertTrue(kw["start_new_session"])
            self.assertTrue(os.path.isfile(os.path.join(proj, "work", "autopilot", "driver.out")))

    def test_a_second_driver_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(ap, "running_drivers", return_value=[1234]):
                with self.assertRaises(SystemExit) as e:
                    ap.main([td, "--detach"])
            self.assertIn("already running", str(e.exception.code))

    def test_this_process_is_never_its_own_rival(self):
        self.assertNotIn(os.getpid(), ap.running_drivers("projects/none"))


if __name__ == "__main__":
    unittest.main()
