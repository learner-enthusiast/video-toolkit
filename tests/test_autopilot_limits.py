"""Autopilot must recognise Claude's usage-limit messages and wait for the stated reset (pipeline/autopilot.md)."""
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402


def _fmt(t: datetime) -> str:
    return t.strftime("%I:%M%p").lstrip("0").lower()


class _FakeClaude:
    """Stands in for `claude -p`: a usage-limit failure first, then a normal run."""

    def __init__(self, final: str):
        self.runs = [(1, {}, "", "You've hit your 5-hour limit · resets 1:50am (Asia/Kolkata)"),
                     (0, {"result": final, "usage": {}}, "", "")]

    def __call__(self, cmd, stage):
        return self.runs.pop(0)


class LimitTest(unittest.TestCase):
    def test_limit_messages_match(self):
        for msg in ["You've hit your 5-hour limit · resets 1:50am (Asia/Kolkata)",
                    "You've hit your weekly limit · resets Dec 15",
                    "Claude AI usage limit reached|1797005400",
                    "You've hit your usage limit"]:
            self.assertTrue(ap.LIMIT.search(msg), msg)

    def test_reset_in_the_future_waits_until_then(self):
        t = datetime.now() + timedelta(hours=2)
        wait = ap.Pilot.reset_wait(f"You've hit your 5-hour limit · resets {_fmt(t)} (Asia/Kolkata)")
        self.assertTrue(115 * 60 <= wait <= 125 * 60, wait)

    def test_reset_just_passed_retries_soon_not_tomorrow(self):
        t = datetime.now() - timedelta(minutes=5)
        self.assertLessEqual(ap.Pilot.reset_wait(f"You've hit your 5-hour limit · resets {_fmt(t)}"), 300)

    def test_no_reset_time_retries_later(self):
        self.assertEqual(ap.Pilot.reset_wait("usage limit reached"), ap.LIMIT_RETRY)

    def _run(self, final: str, **kw):
        with tempfile.TemporaryDirectory() as td:
            p = ap.Pilot(td, None, dry=True)
            p.stream_claude = _FakeClaude(final)
            p.notify = lambda *a: None
            sleeps = []

            def sleep(seconds, provider):   # the reset passes
                sleeps.append(provider)
                p.pstate["blocked_until"][provider] = ap.time.time() - 1

            p.limit_sleep = sleep
            codex_full = {"five_hour": {"util": 1.0, "resets": ap.time.time() + 10 * 86400}}
            with mock.patch.dict(ap.pv.LIVE, {"claude": lambda r: {"five_hour": {"util": 0.1, "resets": None}}, "codex": lambda r: codex_full}):
                out = p.run_claude(td, kw.pop("stage", "cut"), "do it", **kw)
            self.assertEqual(sleeps, ["claude"])   # Codex full too: waits for Claude's reset, then runs on Claude
            self.assertEqual(p.provider, "claude")
            return out

    def test_a_stage_run_waits_out_the_limit_and_never_counts_it_as_a_crash(self):
        self.assertEqual(self._run("all done\nSTAGE_DONE"), ("STAGE_DONE", ""))

    def test_a_repair_run_waits_out_the_limit_too(self):
        status, _ = self._run("REPAIRED stale cue file → re-ran resolve_cues", stage="compose", repair=True)
        self.assertEqual(status, "REPAIRED")


if __name__ == "__main__":
    unittest.main()
