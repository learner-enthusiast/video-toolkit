"""Usage-limit checkpoint and restart (pipeline/usage-resume.md)."""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from tools import usage_limit as ul  # noqa: E402
from tools import usage_resume  # noqa: E402
from tools.hooks import usage_checkpoint, usage_statusline  # noqa: E402
import autopilot as ap  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG = ul.config(REPO)
NOW = 1_800_000_000


def event(five=0.63, week=0.37, status="allowed"):
    return {"type": "rate_limit_event", "rate_limit_info": {
        "status": status, "resetsAt": NOW + 3600, "rateLimitType": "five_hour",
        "unifiedWindows": {"five_hour": {"utilization": five, "resetsAt": NOW + 3600},
                           "seven_day": {"utilization": week, "resetsAt": NOW + 86400}}}}


class Parse(unittest.TestCase):
    def test_stream_event_is_a_fraction(self):
        w = ul.windows_from_event(event(0.98))
        self.assertEqual(w["five_hour"], {"util": 0.98, "resets": NOW + 3600})
        self.assertEqual(w["seven_day"]["util"], 0.37)

    def test_statusline_is_percent_even_at_one(self):
        w = ul.windows_from_statusline({"rate_limits": {"five_hour": {"used_percentage": 1, "resets_at": NOW}}})
        self.assertEqual(w["five_hour"]["util"], 0.01)
        self.assertEqual(ul.windows_from_statusline({}), {})

    def test_a_rejected_window_counts_as_full(self):
        w = ul.windows_from_event(event(0.5, status="rejected"))
        self.assertEqual(w["five_hour"]["util"], 1.0)

    def test_thresholds_five_hour_98_weekly_99(self):
        self.assertIsNone(ul.over(ul.windows_from_event(event(0.97, 0.98)), CFG, NOW))
        self.assertEqual(ul.over(ul.windows_from_event(event(0.98)), CFG, NOW)["name"], "five_hour")
        self.assertEqual(ul.over(ul.windows_from_event(event(0.1, 0.99)), CFG, NOW)["name"], "seven_day")

    def test_a_reset_window_is_not_over(self):
        self.assertIsNone(ul.over(ul.windows_from_event(event(0.99)), CFG, NOW + 7200))

    def test_wait(self):
        self.assertEqual(ul.wait_seconds(NOW + 600, 90, NOW), 690)
        self.assertEqual(ul.wait_seconds(None, 90, NOW), 1800)
        self.assertEqual(ul.wait_seconds(NOW - 5, 0, NOW), 60)

    def test_note_is_short_and_a_note_is_used_once(self):
        hit = {"name": "five_hour", "util": 0.98, "resets": NOW}
        note = ul.build_note("t", hit, "task " * 2000, ["a"] * 8)
        self.assertLessEqual(len(note), ul.NOTE_MAX + 20)
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "n", "resume.md")
            ul.write_note(path, note)
            self.assertEqual(ul.take_note(path, CFG), note)
            self.assertEqual(ul.take_note(path, CFG), "")
            ul.write_note(path, note)
            self.assertEqual(ul.take_note(path, CFG, time.time() + CFG["note_max_age_s"] + 10), "")


class Hooks(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.root = self.td.name
        os.makedirs(os.path.join(self.root, "config"))
        shutil.copy(os.path.join(REPO, "config", "usage_limit.json"), os.path.join(self.root, "config"))
        self.tr = os.path.join(self.root, "t.jsonl")
        with open(self.tr, "w") as f:
            f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "build the thing"}}) + "\n")
            f.write(json.dumps({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Bash", "input": {"description": "render beat 3"}}]}}) + "\n")
        self.data = {"session_id": "s1", "transcript_path": self.tr, "cwd": self.root}

    def snapshot(self, five):
        ul.save_snapshot(ul.windows_from_statusline({"rate_limits": {
            "five_hour": {"used_percentage": five, "resets_at": time.time() + 3600}}}), "statusline", self.root)

    def test_statusline_saves_the_snapshot(self):
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": self.root}), \
                mock.patch.object(sys, "stdin", mock.Mock(read=lambda: json.dumps({"rate_limits": {
                    "five_hour": {"used_percentage": 42, "resets_at": NOW}}}))):
            usage_statusline.main()
        self.assertEqual(ul.load_snapshot(CFG, self.root)["five_hour"]["util"], 0.42)

    def test_below_threshold_does_nothing(self):
        self.snapshot(97)
        spawn = mock.Mock()
        self.assertIsNone(usage_checkpoint.run(self.data, self.root, spawn))
        spawn.assert_not_called()

    def test_at_threshold_writes_the_note_and_arms_once(self):
        self.snapshot(98)
        spawn = mock.Mock()
        path = usage_checkpoint.run(self.data, self.root, spawn)
        text = open(path).read()
        self.assertIn("build the thing", text)
        self.assertIn("Bash: render beat 3", text)
        spawn.assert_called_once()
        self.assertIsNone(usage_checkpoint.run(self.data, self.root, spawn))
        spawn.assert_called_once()

    def test_autopilot_subagents_and_the_restarted_run_are_skipped(self):
        self.snapshot(99)
        spawn = mock.Mock()
        with mock.patch.dict(os.environ, {"VT_AUTOPILOT": "1"}):
            self.assertIsNone(usage_checkpoint.run(self.data, self.root, spawn))
        with mock.patch.dict(os.environ, {"VT_USAGE_RESUME": "1"}):
            self.assertIsNone(usage_checkpoint.run(self.data, self.root, spawn))
        self.assertIsNone(usage_checkpoint.run({**self.data, "agent_id": "a"}, self.root, spawn))
        spawn.assert_not_called()

    def test_stale_snapshot_is_ignored(self):
        self.snapshot(99)
        self.assertEqual(ul.load_snapshot(CFG, self.root, time.time() + CFG["snapshot_max_age_s"] + 5), {})


class Resumer(unittest.TestCase):
    def test_skips_when_the_session_was_used_again_or_the_note_is_gone(self):
        with tempfile.TemporaryDirectory() as td:
            note, tr = os.path.join(td, "n.md"), os.path.join(td, "t.jsonl")
            open(note, "w").close()
            open(tr, "w").close()
            self.assertIsNone(usage_resume.skip_reason(note, tr, td, time.time()))
            os.utime(tr, (time.time() + 60, time.time() + 60))
            self.assertEqual(usage_resume.skip_reason(note, tr, td, time.time()), "the session was used again")
            os.remove(note)
            self.assertEqual(usage_resume.skip_reason(note, tr, td, time.time()), "the note is gone")

    def test_runs_a_fresh_claude_with_only_the_note(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "config"))
            shutil.copy(os.path.join(REPO, "config", "usage_limit.json"), os.path.join(td, "config"))
            note = os.path.join(td, "n.md")
            with open(note, "w") as f:
                f.write("# Resume note\nrender beat 3\n")
            done = mock.Mock(returncode=0, stdout="ok", stderr="")
            with mock.patch.object(usage_resume.subprocess, "run", return_value=done) as run, \
                    mock.patch.object(usage_resume, "wait_until"):
                self.assertEqual(usage_resume.main(["--note", note, "--at", "0", "--cwd", td, "--root", td]), 0)
            cmd = run.call_args[0][0]
            self.assertEqual(cmd[:2], ["claude", "-p"])
            self.assertNotIn("--resume", cmd)
            self.assertIn("render beat 3", cmd[2])
            self.assertTrue(os.path.exists(note + ".done"))


class Driver(unittest.TestCase):
    def pilot(self, td):
        p = ap.Pilot(td, None, dry=True)
        p.notify = lambda *a: None
        return p

    LOW = {"five_hour": {"util": 0.1, "resets": None}, "seven_day": {"util": 0.1, "resets": None}}

    def test_stream_event_feeds_the_driver_and_a_hit_switches_to_a_free_codex(self):
        with tempfile.TemporaryDirectory() as td:
            p = self.pilot(td)
            p.windows = ul.windows_from_event(event(0.99))
            p.windows["five_hour"]["resets"] = int(time.time()) + 600
            with mock.patch.object(ap.ui, "sleep") as sleep, \
                    mock.patch.dict(ap.pv.LIVE, {"codex": lambda r: self.LOW}):
                self.assertTrue(p.pick_provider("cut"))
            sleep.assert_not_called()
            self.assertEqual(p.provider, "codex")
            self.assertGreaterEqual(p.pstate["blocked_until"]["claude"], int(time.time()) + 590)

    def test_below_threshold_no_pause_no_live_check(self):
        with tempfile.TemporaryDirectory() as td:
            p = self.pilot(td)
            p.windows = ul.windows_from_event(event(0.5))
            boom = mock.Mock(side_effect=AssertionError("no live check while the provider is fine"))
            with mock.patch.object(ap.ui, "sleep") as sleep, mock.patch.dict(ap.pv.LIVE, {"claude": boom, "codex": boom}):
                self.assertFalse(p.pick_provider("cut"))
            sleep.assert_not_called()
            self.assertEqual(p.provider, "claude")

    def test_retry_after_a_limit_carries_the_limit_log_not_the_old_story(self):
        with tempfile.TemporaryDirectory() as td:
            p = self.pilot(td)
            p.calls = [f"Bash: step {i} · x" for i in range(12)]
            seen = []

            def fake_claude(cmd, stage):
                seen.append(cmd[2])
                return 1, {}, "", "You've hit your 5-hour limit · resets 1:50am"

            def fake_codex(prompt, model, effort, stage):
                seen.append(prompt)
                return 0, {"result": "x\nSTAGE_DONE", "usage": {}}, "", ""
            p.stream_claude, p.stream_codex = fake_claude, fake_codex
            with mock.patch.object(ap.ui, "sleep"), mock.patch.dict(ap.pv.LIVE, {"codex": lambda r: self.LOW}):
                self.assertEqual(p.run_claude(td, "cut", "do it"), ("STAGE_DONE", ""))
            self.assertEqual(p.provider, "codex")
            self.assertIn("# Limit log", seen[1])
            self.assertIn("step 11", seen[1])
            self.assertNotIn("step 3 ", seen[1])


if __name__ == "__main__":
    unittest.main()
