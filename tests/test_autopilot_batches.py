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

    def run_seq(self, rcs, gpu):
        seq = list(rcs)

        def popen(*a, **k):
            rc = seq.pop(0)
            self.launched.append(rc)
            return _Proc(rc)
        report = mock.Mock(stdout="| job | state |", returncode=0)
        with mock.patch.object(ap.subprocess, "Popen", popen), mock.patch.object(ap.subprocess, "run", return_value=report), \
                mock.patch.object(self.pilot, "gpu_failure", return_value=gpu), \
                mock.patch.object(self.pilot, "wait_for_vram") as wait:
            ctx = self.pilot.batch(self.state, self.td.name, "compose", self.path, False)
        return ctx, wait

    def test_a_gpu_failure_is_re_run_once_before_any_claude_session(self):
        ctx, wait = self.run_seq([1, 0], gpu=True)
        self.assertEqual(self.launched, [1, 0])
        wait.assert_called_once()
        self.assertIn("finished", ctx)
        self.assertEqual([r["kind"] for r in self.state["run_stats"]], ["retry"])

    def test_the_gpu_retry_counts_toward_fails_twice(self):
        ctx, _ = self.run_seq([1, 1], gpu=True)
        self.assertEqual(self.launched, [1, 1])
        self.assertTrue(ctx.startswith("FAILED_TWICE"))

    def test_other_failures_go_to_claude_at_once(self):
        ctx, wait = self.run_seq([1], gpu=False)
        self.assertEqual(self.launched, [1])
        wait.assert_not_called()
        self.assertIn("FAILED (first failure", ctx)

    def test_gpu_failure_reads_the_failed_job_log_tail(self):
        log = os.path.join(self.td.name, "a.log")
        for text, want in (("x\ntorch.cuda.OutOfMemoryError: CUDA out of memory", True),
                           ("RuntimeError: CUDA error: device busy", True), ("KeyError: 'words'", False)):
            with open(log, "w") as f:
                f.write(text)
            with mock.patch.object(self.pilot, "failed_logs", return_value=[log]):
                self.assertEqual(self.pilot.gpu_failure(self.path), want, text)


class ResumeTest(unittest.TestCase):
    """A batch continuation resumes the yielding session: (gap <= 240 s AND ctx < 120k) OR ctx < 90k at any gap."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.pilot = ap.Pilot(self.td.name, None, dry=True)
        self.pilot.rcfg = {"resume_max_gap_s": 240, "resume_max_ctx_tokens": 120000, "resume_cold_ctx_tokens": 90000}
        self.t0 = 1000.0

    def tearDown(self):
        self.td.cleanup()

    def state(self, ctx, stage="compose"):
        return {"session": {"id": "sess-1", "stage": stage, "ended_at": self.t0, "ctx": ctx}}

    PEND = {"stage": "compose", "kind": "continue", "arg": "report", "resume_ok": True}

    def rid(self, ctx, gap, stage="compose", pend=None, st=None):
        return self.pilot.resume_id(self.state(ctx) if st is None else st, stage, pend or self.PEND, self.t0 + gap)

    def test_warm_branch_gap_and_context(self):
        self.assertEqual(self.rid(110000, 200), "sess-1")
        self.assertIsNone(self.rid(110000, 241))     # too late, and not cold
        self.assertIsNone(self.rid(120000, 10))      # context at the cap

    def test_cold_branch_small_context_any_gap(self):
        self.assertEqual(self.rid(89999, 5000), "sess-1")
        self.assertIsNone(self.rid(90000, 5000))

    def test_never_resume_across_stage_change_or_other_kinds(self):
        self.assertIsNone(self.rid(50000, 10, stage="deliver"))
        for kind in ("fix", "gate", "batch"):
            self.assertIsNone(self.rid(50000, 10, pend={**self.PEND, "kind": kind}))
        self.assertIsNone(self.rid(50000, 10, pend={k: v for k, v in self.PEND.items() if k != "resume_ok"}))
        self.assertIsNone(self.rid(50000, 10, st={"session": None}))
        self.assertIsNone(self.rid(0, 10, st={}))

    def test_repair_clears_the_session(self):
        st = self.state(50000)
        with mock.patch.object(self.pilot, "dry", False), \
                mock.patch.object(self.pilot, "run_claude", return_value=("GIVE_UP", "x")), \
                mock.patch.object(self.pilot, "projects", return_value=[]), \
                mock.patch.object(self.pilot, "protected_snapshot", return_value={}), \
                mock.patch.object(self.pilot, "save"):
            try:
                self.pilot.repair(st, self.td.name, "compose", "step", "failed")
            except Exception:
                pass
        self.assertIsNone(st["session"])

    def run_cmd(self, resume, waited=False, fail_resume=False):
        cmds = []

        def stream(cmd, stage):
            cmds.append(list(cmd))
            if fail_resume and "--resume" in cmd:
                return 1, {}, "no such session", ""
            return 0, {"result": "ok\nSTAGE_DONE", "usage": {}}, "", ""
        with mock.patch.object(self.pilot, "stream_claude", stream), \
                mock.patch.object(self.pilot, "hold_for_reset", return_value=waited), \
                mock.patch.object(ap.ul, "take_note", return_value=None):
            self.pilot.run_claude(self.td.name, "compose", "short", resume=resume, fresh_prompt="FULL")
        return cmds

    def test_run_claude_resumes_with_the_short_prompt(self):
        (cmd,) = self.run_cmd("sess-1")
        self.assertEqual(cmd[cmd.index("--resume") + 1], "sess-1")
        self.assertEqual(cmd[2], "short")
        self.assertEqual(self.pilot.run_info["mode"], "resumed")

    def test_a_usage_limit_wait_makes_it_fresh(self):
        (cmd,) = self.run_cmd("sess-1", waited=True)
        self.assertNotIn("--resume", cmd)
        self.assertEqual(cmd[2], "FULL")

    def test_a_failed_resume_falls_back_to_a_fresh_run(self):
        first, second = self.run_cmd("sess-1", fail_resume=True)
        self.assertIn("--resume", first)
        self.assertNotIn("--resume", second)
        self.assertEqual(second[2], "FULL")


class StagePromptTest(unittest.TestCase):
    def test_stage_prompt_points_to_the_slim_contract_not_the_driver_doc(self):
        with tempfile.TemporaryDirectory() as td:
            pilot = ap.Pilot(td, None, dry=True)
            text = pilot.stage_prompt(td, "compose", {"done": []})
            short = pilot.stage_prompt(td, "compose", {"done": []}, "report", resumed=True)
        self.assertIn("pipeline/autopilot-stage.md", text)
        self.assertNotIn("pipeline/autopilot.md", text)
        self.assertIn("STAGE_DONE", short)          # a resumed run is reminded of the status line
        self.assertNotIn("pipeline/stages.md", short)


if __name__ == "__main__":
    unittest.main()
