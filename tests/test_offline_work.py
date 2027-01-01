"""Work the driver does while the AI is at its usage limit (pipeline/offline-work.md)."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402
from tools import offline_work as off  # noqa: E402


def write(path: str, text: str = "x") -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return os.path.abspath(path)


class OfflineWorkTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name

    def job(self, name: str, command: str) -> str:
        return write(os.path.join(self.root, "p/work/jobs", name), f"01-{name[:-6]} | 60 | out | {command}\n")

    def test_only_never_started_projects_with_a_recording_are_prepped(self):
        for name, raw in (("new", True), ("no-video", False), ("started", True)):
            write(os.path.join(self.root, "projects", name, "editing-prompt.md"))
            if raw:
                write(os.path.join(self.root, "projects", name, "raw/take.mp4"))
        os.makedirs(os.path.join(self.root, "projects/started/work/transcripts"))
        self.assertEqual(off.unprepped(self.root), [os.path.join("projects", "new")])

    def test_batches_that_are_safe_run_and_the_rest_wait_for_the_ai(self):
        plain = self.job("audio.batch", "vt-python tools/x.py")
        self.job("ai.batch", "claude -p hello")
        self.job("final.batch", "tools/jobs/render_chain.sh Main")
        done = self.job("ran.batch", "true")
        write(os.path.join(os.path.dirname(done), "01-ran.status"), "state=done")
        none = {"storyboard": {"approved": False}, "stills": {"approved": False}}
        with mock.patch.object(off.pst, "authoritative_approvals", return_value={"approvals": none}):
            ready, held = off.ready_batches(os.path.join(self.root, "p"), {}, time.time() - 60)
        self.assertEqual(ready, [plain])
        self.assertEqual(len(held), 2)
        self.assertEqual(off.ready_batches(os.path.join(self.root, "p"), {plain: {"sha": off.sha(plain)}},
                                           time.time() + 60), ([], []))

    def test_the_limit_wait_does_the_work_then_sleeps_only_the_rest(self):
        p = ap.Pilot(self.root, None, dry=True)
        p.notify = lambda *a: None
        seen = []
        p.offline_work = lambda end: seen.append(end)
        with mock.patch.object(ap.ui, "sleep") as sleep:
            p.limit_sleep(600, "claude")
        self.assertEqual(len(seen), 1)
        self.assertTrue(590 <= sleep.call_args.args[0] <= 600)

    def test_a_failed_offline_batch_does_not_use_up_a_try(self):
        p = ap.Pilot(os.path.join(self.root, "p"), None, dry=True)
        p.dry, p.stage = False, None
        path = self.job("audio.batch", "false")
        p.ap = {"batches": {}}
        p.save = p.say = p.log = lambda *a, **k: None
        p.batch = lambda state, *a: state["batches"].update({path: {"rc": 1, "fails": 1}})
        with mock.patch.object(off, "unprepped", return_value=[]):
            p.offline_work(None)
        self.assertEqual(p.ap["batches"], {})
        self.assertIn("FAILED", p.offline_notes[0])


if __name__ == "__main__":
    unittest.main()
