"""A CONTINUE is a stall only when the run changed no work file (uber-surge-pricing: a false CONTINUE-loop repair)."""
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402


class StallTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.p = self.td.name
        for d in ("work/remotion/src", "work/autopilot", "work/logs", "work/prompts", "work/remotion/node_modules/x"):
            os.makedirs(os.path.join(self.p, d))
        self.t0 = time.time() - 1   # files written below are newer than the run start

    def tearDown(self):
        self.td.cleanup()

    def touch(self, rel):
        with open(os.path.join(self.p, rel), "w") as f:
            f.write("x")

    def test_bookkeeping_alone_is_no_progress(self):
        for rel in ("log.md", "project-state.json", "work/autopilot/flags.md", "work/logs/a.log",
                    "work/prompts/p.md", "work/remotion/node_modules/x/a.js"):
            self.touch(rel)
        self.assertFalse(ap.Pilot.changed_since(self.p, self.t0))

    def test_a_scene_file_is_progress(self):
        self.touch("work/remotion/src/Scene.tsx")
        self.assertTrue(ap.Pilot.changed_since(self.p, self.t0))

    def test_older_files_are_no_progress(self):
        self.touch("work/remotion/src/Scene.tsx")
        self.assertFalse(ap.Pilot.changed_since(self.p, time.time() + 5))


class RunsTableTest(unittest.TestCase):
    def test_runs_table_counts_kinds_setup_tokens_cost_and_driver_doc_reads(self):
        rows = [
            {"stage": "compose", "kind": "fresh", "first": 60000, "tokens": 900000, "cost": 3.0, "reads": 0},
            {"stage": "compose", "kind": "resumed", "first": 110000, "tokens": 200000, "cost": 0.5, "reads": 0},
            {"stage": "compose", "kind": "retry", "first": 0, "tokens": 0, "cost": 0, "reads": 0},
            {"stage": "compose", "kind": "repair", "first": 40000, "tokens": 50000, "cost": 0.2, "reads": 2},
            {"stage": "deliver", "kind": "fresh", "first": 55000, "tokens": 400000, "cost": 1.5, "reads": 1},
        ]
        text = "\n".join(ap.Pilot.runs_table({"run_stats": rows}))
        self.assertIn("| stage | fresh | resumed | continue | repair | fix | retry |", text)
        self.assertIn("| Compose | 1 | 1 | 0 | 1 | 0 | 1 | 210,000 | 1,150,000 | $3.70 | 0 |", text)  # repair reads don't count
        self.assertIn("| Deliver | 1 | 0 | 0 | 0 | 0 | 0 | 55,000 | 400,000 | $1.50 | 1 |", text)
        self.assertEqual(ap.Pilot.runs_table({}), [])

    def test_stream_captures_session_context_first_turn_and_driver_doc_reads(self):
        import json as j

        def ev(**k):
            return j.dumps(k) + "\n"
        lines = [
            ev(type="system", session_id="abc"),
            ev(type="assistant", session_id="abc", message={"usage": {"input_tokens": 3, "cache_creation_input_tokens": 50000,
               "cache_read_input_tokens": 0}, "content": [{"type": "tool_use", "name": "Read",
               "input": {"file_path": "/x/pipeline/autopilot.md"}}]}),
            ev(type="assistant", session_id="abc", message={"usage": {"input_tokens": 5, "cache_creation_input_tokens": 100,
               "cache_read_input_tokens": 70000}, "content": [{"type": "tool_use", "name": "Read",
               "input": {"file_path": "/x/pipeline/autopilot-stage.md"}}]}),
            ev(type="result", session_id="abc", result="STAGE_DONE", usage={}),
        ]

        class P:
            stdout, stderr = lines, []

            def wait(self):
                return 0
        with tempfile.TemporaryDirectory() as td:
            pilot = ap.Pilot(td, None, dry=True)
            from unittest import mock
            with mock.patch.object(ap.subprocess, "Popen", return_value=P()):
                pilot.stream_claude(["claude"], "compose")
        info = pilot.run_info
        self.assertEqual((info["session_id"], info["ctx"], info["first_turn"], info["reads"]), ("abc", 70105, 50003, 1))

    def test_a_resumed_run_is_progress_like_any_other(self):
        # progress is judged by changed work files, not by how the run started (resumed or fresh)
        with tempfile.TemporaryDirectory() as p:
            os.makedirs(os.path.join(p, "work/remotion/src"))
            t0 = time.time() - 1
            with open(os.path.join(p, "work/remotion/src/Scene.tsx"), "w") as f:
                f.write("x")
            self.assertTrue(ap.Pilot.changed_since(p, t0))


if __name__ == "__main__":
    unittest.main()
