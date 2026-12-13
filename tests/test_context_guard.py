"""Context guard hook, and the two token-logging gaps it was added with."""
import json
import os
import tempfile
import unittest
from unittest import mock

from tools import stage_record
from tools.hooks import context_guard, projlog

CFG = {"warn_tokens": 200000, "handoff_tokens": 300000, "repeat_every_tokens": 50000}
SID = "s1"


def line(ts, mid, cache_read, side=False):
    return json.dumps({"type": "assistant", "timestamp": ts, "isSidechain": side, "message": {
        "id": mid, "model": "claude-sonnet-5-5", "usage": {"input_tokens": 1, "cache_creation_input_tokens": 0,
                                                           "cache_read_input_tokens": cache_read, "output_tokens": 1}}}) + "\n"


class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.root = self.td.name
        os.makedirs(os.path.join(self.root, "config"))
        with open(os.path.join(self.root, "config", "context.json"), "w") as f:
            json.dump(CFG, f)
        self.project = os.path.join(self.root, "projects", "demo-video")
        os.makedirs(os.path.join(self.project, "work"))
        self.log = os.path.join(self.project, "log.md")
        with open(self.log, "w") as f:
            f.write("# Log: demo-video\n")
        self.transcript = os.path.join(self.root, "t.jsonl")
        open(self.transcript, "w").close()

    def say(self, tokens, **extra):
        with open(self.transcript, "w") as f:
            f.write(line("2026-01-01T00:00:00.000Z", "m", tokens) + line("2026-01-01T00:00:01.000Z", "side", 9, True))
        return context_guard.run({"session_id": SID, "transcript_path": self.transcript, **extra}, self.root)


class GuardTest(Base):
    def test_it_speaks_once_per_level_and_hands_off_at_the_limit(self):
        self.assertIsNone(self.say(150000))
        self.assertIn("Finish the current step", self.say(210000))
        self.assertIsNone(self.say(240000))
        self.assertIn("Finish the current step", self.say(260000))
        self.assertIn("HAND OFF NOW", self.say(320000))
        self.assertIsNone(self.say(50000))          # compacted
        self.assertIsNotNone(self.say(205000))

    def test_a_subagent_call_is_ignored(self):
        self.assertIsNone(self.say(900000, agent_id="a1"))

    def test_autopilot_runs_hand_off_earlier_with_continue(self):
        with open(os.path.join(self.root, "config", "context.json"), "w") as f:
            json.dump({**CFG, "autopilot": {"warn_tokens": 160000, "handoff_tokens": 200000}}, f)
        with mock.patch.dict(os.environ, {"VT_AUTOPILOT": "1"}):
            self.assertIsNone(self.say(150000))
            self.assertIn("After the current step", self.say(165000))
            text = self.say(215000)
        self.assertIn("Now:", text)
        self.assertIn("CONTINUE", text)
        self.assertNotIn("/clear", text)
        with mock.patch.dict(os.environ, {"VT_AUTOPILOT": ""}):
            self.assertIsNone(self.say(100000))          # back to the interactive levels (and a reset)
            self.assertIsNone(self.say(170000))


class LoggingGapTest(Base):
    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {"PROJLOG_NO_WAIT": "1"})
        env.start()
        self.addCleanup(env.stop)

    def stop(self):
        projlog.cmd_tokens({"session_id": SID, "transcript_path": self.transcript}, self.root)

    def read(self):
        with open(self.log) as f:
            return f.read()

    def test_subagent_usage_written_before_the_wake_up_is_counted(self):
        projlog.cmd_prompt({"session_id": SID, "prompt": "go on projects/demo-video"}, self.root)
        with open(self.transcript, "a") as f:
            f.write(line(projlog.utc_now_iso(), "m1", 100))
        self.stop()
        subagents = os.path.join(self.root, "t", "subagents")
        os.makedirs(subagents)
        with open(os.path.join(subagents, "agent-a.jsonl"), "w") as f:
            f.write(line(projlog.utc_now_iso(), "sub1", 5000, True))
        import time
        time.sleep(0.01)
        projlog.cmd_prompt({"session_id": SID, "prompt": "<task-notification>\ndone"}, self.root)
        with open(self.transcript, "a") as f:
            f.write(line(projlog.utc_now_iso(), "m2", 10))
        self.stop()
        log = self.read()
        self.assertIn("cache read 110 ", log)
        self.assertIn("cache read 5,000 ", log)
        self.assertIn("subagents 1", log)

    def test_a_project_named_without_its_path_is_logged(self):
        projlog.cmd_prompt({"session_id": SID, "prompt": "Deliver stage for Demo-Video"}, self.root)
        self.assertIn("**Prompt:**", self.read())
        self.assertIsNone(projlog.project_by_name(self.root, "the demo-video-2 one"))

    def test_a_record_made_before_the_footer_is_filled_in_later(self):
        path = stage_record.write_record(self.project, "cut")
        with open(path) as f:
            self.assertEqual(json.load(f)["turns"], 0)
        with open(self.log, "a") as f:
            f.write("\n## 2026-01-05 10:00 IST · cut\n\n**Finished** 10:05:00 · **Took** 5 m 00 s\n**Stage:** cut\n"
                    "**Tokens:** input 1 · cache write 2 · cache read 3 · output 4 (main session; subagents: none)\n")
        self.assertEqual(stage_record.refresh(self.project), [path])
        with open(path) as f:
            record = json.load(f)
        self.assertEqual((record["turns"], record["tokens"]["main"]["cache_read"]), (1, 3))
        self.assertEqual(stage_record.refresh(self.project), [])


if __name__ == "__main__":
    unittest.main()
