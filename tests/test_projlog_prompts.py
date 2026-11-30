"""The log hook records my prompts only; turns woken by subagents or tasks add to my last entry's footer."""
import json
import os
import tempfile
import unittest
from unittest import mock

from tools.hooks import projlog

SID = "sess"
SYSTEM = ('<agent-message from="a18">\n[Subagent hand-back] done', "<task-notification>\n<task-id>b1</task-id>",
          '<cross-session-message from="x">hi', "[SYSTEM NOTIFICATION - NOT USER INPUT]\nx", "[Subagent hand-back] x",
          "Another Claude session sent a message while you were working:", "  \n<task-notification>x")
MINE = ("fix the hook in projects/demo", "<pasted_content id=\"1\">\nrecord only real prompts, not <task-notification>\n</pasted_content>",
        "why did <agent-message ...> show up in the log?")


def assistant(ts, mid, n):
    return {"type": "assistant", "timestamp": ts, "message": {"id": mid, "model": "claude-sonnet-5-5", "usage": {
        "input_tokens": n, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 1}}}


class PromptFilterTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = self.td.name
        project = os.path.join(self.root, "projects", "demo")
        os.makedirs(os.path.join(project, "work"))
        with open(os.path.join(project, "log.md"), "w") as f:
            f.write("# Log: demo\n")
        self.log = os.path.join(project, "log.md")
        self.transcript = os.path.join(self.root, "t.jsonl")
        open(self.transcript, "w").close()
        self.env = mock.patch.dict(os.environ, {"PROJLOG_NO_WAIT": "1"})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.td.cleanup()

    def prompt(self, text):
        projlog.cmd_prompt({"session_id": SID, "prompt": text}, self.root)

    def turn(self, mid, tokens):
        """one assistant message now, then the Stop hook"""
        with open(self.transcript, "a") as f:
            f.write(json.dumps(assistant(projlog.utc_now_iso(), mid, tokens)) + "\n")
        projlog.cmd_tokens({"session_id": SID, "transcript_path": self.transcript}, self.root)

    def read(self):
        with open(self.log) as f:
            return f.read()

    def prompts_saved(self):
        folder = os.path.join(self.root, "projects", "demo", "work", "prompts")
        return os.listdir(folder) if os.path.isdir(folder) else []

    def test_what_counts_as_my_prompt(self):
        for text in SYSTEM:
            self.assertTrue(projlog.is_system_prompt(text), text)
        for text in MINE:
            self.assertFalse(projlog.is_system_prompt(text), text)

    def test_a_system_message_adds_no_entry_even_if_it_names_a_project(self):
        self.prompt("<task-notification>\nrender of projects/demo done")
        self.assertEqual(self.read(), "# Log: demo\n")
        self.assertEqual(self.prompts_saved(), [])
        self.assertFalse(os.path.exists(os.path.join(self.root, ".current-project")))

    def test_a_wake_up_during_my_turn_keeps_that_turn(self):
        self.prompt(MINE[0])
        self.prompt(SYSTEM[0])
        self.turn("m1", 100)
        log = self.read()
        self.assertEqual((log.count("## "), log.count("**Tokens:**"), len(self.prompts_saved())), (1, 1, 1))
        self.assertIn("input 100 ", log)

    def test_a_wake_up_after_my_turn_extends_the_same_footer(self):
        self.prompt(MINE[0])
        self.turn("m1", 100)
        for i, mid in enumerate(("m2", "m3")):
            self.prompt(SYSTEM[1])
            self.turn(mid, 10 * (i + 1))
        log = self.read()
        self.assertEqual((log.count("## "), log.count("**Prompt:**"), log.count("**Finished**"), log.count("**Tokens:**")), (1, 1, 1, 1))
        self.assertIn("input 130 ", log)
        self.assertIn("**Calls:** main 3 ", log)

    def test_a_prompt_with_no_project_does_not_hand_its_wake_ups_to_an_older_entry(self):
        self.prompt(MINE[0])
        self.turn("m1", 100)
        os.remove(os.path.join(self.root, ".current-project"))
        self.prompt("toolkit maintenance")
        self.turn("m2", 5000)
        self.prompt(SYSTEM[1])
        self.turn("m3", 7000)
        self.assertIn("input 100 ", self.read())
        self.assertNotIn("5,1", self.read())
        self.assertNotIn("7,", self.read().split("**Tokens:**")[1])


if __name__ == "__main__":
    unittest.main()
