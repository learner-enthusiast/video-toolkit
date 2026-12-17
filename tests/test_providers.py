"""Claude → Codex failover: provider choice, usage parsing, limit flag, limit log, Codex raw/ guard
(pipeline/provider-failover.md)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from tools import limit_flag as lf  # noqa: E402
from tools import limit_log as llog  # noqa: E402
from tools import providers as pv  # noqa: E402

TH = {"five_hour": 0.98, "seven_day": 0.99}
FREE = {"five_hour": {"util": 0.2, "resets": None}, "seven_day": {"util": 0.3, "resets": None}}


def full(resets):
    return {"five_hour": {"util": 1.0, "resets": resets}}


class Clock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t

    def sleep(self, seconds, provider):
        self.t += seconds


def state(current="claude", **blocked):
    st = pv.load_state(os.path.join(ROOT, "nonexistent"))
    st["current"] = current
    st["blocked_until"].update(blocked)
    return st


class Choose(unittest.TestCase):
    def test_first_run_ever_is_claude_and_needs_no_check(self):
        st = state()
        self.assertEqual(pv.choose(st, TH, live=lambda p: self.fail("no live check")), "claude")

    def test_claude_limit_switches_to_a_free_codex(self):   # plan test 2
        c = Clock()
        st = state("claude", claude=c.t + 3600)
        self.assertEqual(pv.choose(st, TH, now_fn=c, live=lambda p: FREE, sleep=c.sleep), "codex")
        self.assertEqual(st["current"], "codex")

    def test_both_blocked_waits_for_the_earlier_reset(self):   # plan test 3
        c = Clock()
        st = state("claude", claude=c.t + 7200)
        slept = []
        readings = {"codex": [full(c.t + 3600), FREE]}

        def live(p):
            return readings[p].pop(0)
        out = pv.choose(st, TH, now_fn=c, live=live, sleep=lambda s, p: (slept.append(p), c.sleep(s, p)))
        self.assertEqual((out, slept), ("codex", ["codex"]))

    def test_a_claude_reset_while_on_codex_does_not_switch_back(self):   # plan test 4
        c = Clock()
        st = state("codex", claude=c.t - 10)   # Claude's reset passed; Codex is fine
        self.assertEqual(pv.choose(st, TH, now_fn=c, live=lambda p: self.fail("no check")), "codex")

    def test_after_its_own_reset_the_current_provider_stays_if_free(self):
        c = Clock()
        st = state("claude", claude=c.t - 10, codex=c.t + 99999)
        self.assertEqual(pv.choose(st, TH, now_fn=c, live=lambda p: FREE if p == "claude" else self.fail(p)), "claude")
        self.assertIsNone(st["blocked_until"]["claude"])

    def test_a_provider_at_its_threshold_is_not_free(self):
        c = Clock()
        st = state("claude", claude=c.t + 1000)
        at98 = {"five_hour": {"util": 0.98, "resets": c.t + 50}}
        readings = {"codex": [at98, FREE]}
        slept = []
        out = pv.choose(st, TH, now_fn=c, live=lambda p: readings[p].pop(0),
                        sleep=lambda s, p: (slept.append(p), c.sleep(s, p)))
        self.assertEqual((out, slept), ("codex", ["codex"]))   # at 98 % it waited for Codex's reset first


class Parse(unittest.TestCase):
    def test_codex_session_log_and_app_server_shapes(self):
        log = {"primary": {"used_percent": 42.0, "window_minutes": 300, "resets_at": 10},
               "secondary": {"used_percent": 7.0, "window_minutes": 10080, "resets_at": 20},
               "rate_limit_reached_type": None}
        app = {"primary": {"usedPercent": 42, "windowDurationMins": 300, "resetsAt": 10},
               "secondary": {"usedPercent": 7, "windowDurationMins": 10080, "resetsAt": 20}}
        want = {"five_hour": {"util": 0.42, "resets": 10}, "seven_day": {"util": 0.07, "resets": 20}}
        self.assertEqual(pv.codex_windows(log), want)
        self.assertEqual(pv.codex_windows(app), want)

    def test_reached_marks_the_fullest_window_full(self):
        rl = {"primary": {"used_percent": 99.0, "window_minutes": 300, "resets_at": 10},
              "secondary": {"used_percent": 50.0, "window_minutes": 10080, "resets_at": 20},
              "rate_limit_reached_type": "primary"}
        self.assertEqual(pv.codex_windows(rl)["five_hour"]["util"], 1.0)

    def test_several_windows_over_use_the_latest_reset(self):
        w = {"five_hour": {"util": 0.99, "resets": 2_000_000_100}, "seven_day": {"util": 0.995, "resets": 2_000_900_000}}
        self.assertEqual(pv.over(w, TH, now=2_000_000_000)["name"], "seven_day")


class FlagAndLog(unittest.TestCase):
    def test_flag_asks_until_next_is_written_and_stop_blocks_once(self):
        with tempfile.TemporaryDirectory() as td:
            log, flag = os.path.join(td, "limit-log.md"), os.path.join(td, "limit.flag")
            text = llog.build(project="p", stage="Cut", provider="codex", model="m", why="w", done=[], runs="r",
                              batches=[], running=[], files=[], recent=[])
            llog.write(log, text)
            env = {"VT_AUTOPILOT": "1", "VT_LIMIT_FLAG": flag}
            self.assertEqual(lf.post_tool_text(env), "")   # no flag yet
            lf.raise_flag(flag, "codex", "five_hour", 0.985, log)
            self.assertIn("USAGE LIMIT", lf.post_tool_text(env))
            self.assertTrue(lf.stop_reason(env, False))
            self.assertEqual(lf.stop_reason(env, False), "")   # only once
            llog.write(log, text.replace(f"### Next\n{lf.PLACEHOLDER}", "### Next\nrun tools/cut/pace.py --check"))
            self.assertEqual(lf.post_tool_text(env), "")
            self.assertEqual(lf.post_tool_text({"VT_LIMIT_FLAG": flag}), "")   # not under autopilot

    def test_rebuild_keeps_the_agent_part(self):
        part = f"{lf.AGENT_START}\n### Next\ndo X\n{lf.AGENT_END}"
        text = llog.build(project="p", stage="Cut", provider="claude", model="m", why="w", done=["Prep"], runs="r",
                          batches=[], running=[], files=[], recent=[], keep_agent=part)
        self.assertIn("do X", text)
        self.assertEqual(llog.agent_part(text), part)


class CodexHook(unittest.TestCase):
    def hook(self, payload, env=None):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "hooks", "codex_hook.py")],
                           input=json.dumps({"cwd": ROOT, **payload}), capture_output=True, text=True,
                           env=dict(os.environ, **(env or {})), timeout=30)
        return r.stdout

    def denied(self, cmd):
        return "deny" in self.hook({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": cmd}})

    def test_raw_writes_are_denied_reads_pass(self):
        for cmd in ["cp a.mp4 projects/x/raw/a.mp4", "echo hi > projects/x/raw/n.txt", "rm projects/x/raw/a.mp4",
                    "mv projects/x/raw/a.mp4 projects/x/work/a.mp4", "ffmpeg -i a.wav -y projects/x/raw/b.wav"]:
            self.assertTrue(self.denied(cmd), cmd)
        for cmd in ["cp projects/x/raw/a.mp4 projects/x/work/a.mp4", "ffprobe projects/x/raw/a.mp4",
                    "ffmpeg -i projects/x/raw/a.mp4 -y projects/x/work/a.wav", "ls projects/x/raw/"]:
            self.assertFalse(self.denied(cmd), cmd)

    def test_apply_patch_into_raw_is_denied(self):
        out = self.hook({"hook_event_name": "PreToolUse", "tool_name": "apply_patch",
                         "tool_input": {"command": "*** Begin Patch\n*** Add File: projects/x/raw/n.txt\n+x\n"}})
        self.assertIn("deny", out)


class ClaudeHook(unittest.TestCase):
    def test_flag_reaches_claude_post_tool_use_and_stop_failure_is_recorded(self):
        from tools.hooks import usage_checkpoint as uc
        with tempfile.TemporaryDirectory() as td:
            log, flag = os.path.join(td, "limit-log.md"), os.path.join(td, "limit.flag")
            llog.write(log, llog.build(project="p", stage="Cut", provider="claude", model="m", why="w", done=[],
                                       runs="r", batches=[], running=[], files=[], recent=[]))
            env = {"VT_AUTOPILOT": "1", "VT_LIMIT_FLAG": flag}
            self.assertIsNone(uc.autopilot({"hook_event_name": "PostToolUse"}, env))
            lf.raise_flag(flag, "claude", "five_hour", 0.99, log)
            out = uc.autopilot({"hook_event_name": "PostToolUse"}, env)
            self.assertIn("USAGE LIMIT", out["hookSpecificOutput"]["additionalContext"])
            self.assertEqual(uc.autopilot({"hook_event_name": "Stop"}, env)["decision"], "block")
            uc.autopilot({"hook_event_name": "StopFailure", "error": "rate_limit"}, env)
            self.assertTrue(os.path.exists(flag + ".stopfailure"))
            lf.clear_flag(flag)
            self.assertFalse(os.path.exists(flag + ".stopfailure"))


if __name__ == "__main__":
    unittest.main()
