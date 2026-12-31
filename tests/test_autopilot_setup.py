"""Autopilot sets a half-made project up itself: missing scaffold pieces and editing-prompt.md (pipeline/autopilot.md)."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import autopilot as ap  # noqa: E402

BODY = "# Build: demo-video (9:16 reel)\n\n**Project:** `projects/demo-video/`\n" + "A spoken line. " * 40


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.proj = os.path.join(self.td.name, "demo-video")
        write(os.path.join(self.proj, "raw", "take.mp4"), "x")   # what the hook leaves: raw/ and log.md
        write(os.path.join(self.proj, "log.md"), "# Log: demo-video\n\nmine\n")

    def tearDown(self):
        self.td.cleanup()

    def test_missing_pieces_are_made_and_nothing_is_overwritten(self):
        made = ap.ensure_scaffold(self.proj)
        self.assertEqual(made, ["assets", os.path.join("work", "logs"), "out", "project-state.json"])
        with open(os.path.join(self.proj, "project-state.json")) as f:
            self.assertIn("stage", json.load(f))
        with open(os.path.join(self.proj, "log.md")) as f:
            self.assertIn("mine", f.read())
        self.assertEqual(ap.ensure_scaffold(self.proj), [])

    def test_dry_run_creates_nothing(self):
        self.assertIn("out", ap.ensure_scaffold(self.proj, dry=True))
        self.assertFalse(os.path.isdir(os.path.join(self.proj, "out")))

    def test_broken_shared_python_stops_before_running_or_waiving_prep(self):
        with tempfile.TemporaryDirectory() as launchers:
            wrapper = os.path.join(launchers, "vt-python")
            write(wrapper, '#!/bin/sh\nexec /missing/shared/venv/bin/python "$@"\n')
            os.chmod(wrapper, 0o755)
            with mock.patch.dict(os.environ, PATH=launchers, HOME=self.td.name, AUTOPILOT_INHIBITED="1"), \
                    mock.patch.object(ap, "running_drivers", return_value=[]), \
                    mock.patch.object(ap.Pilot, "run") as run:
                self.assertIn("/missing/shared/venv/bin/python", ap.prep_runtime_error())
                self.assertEqual(ap.main([self.proj, "--providers", "codex"]), 1)
                run.assert_not_called()

    def test_opted_in_host_repairs_then_rechecks_the_launchers(self):
        write(os.path.join(self.td.name, "video-toolkit", "auto-repair-prep"), "")
        with mock.patch.dict(os.environ, HOME=self.td.name), \
                mock.patch.object(ap, "prep_runtime_error", side_effect=["missing torch", None]), \
                mock.patch.object(ap.subprocess, "run", return_value=ap.subprocess.CompletedProcess([], 0)) as repair:
            self.assertIsNone(ap.ensure_prep_runtime())
            repair.assert_called_once_with(["bash", os.path.join(ap.ROOT, "tools", "setup_prep_runtime.sh")])

    def test_missing_whisper_cli_is_detected_after_a_working_python_probe(self):
        with tempfile.TemporaryDirectory() as launchers:
            wrapper = os.path.join(launchers, "vt-python")
            write(wrapper, "#!/bin/sh\nexit 0\n")
            os.chmod(wrapper, 0o755)
            with mock.patch.dict(os.environ, PATH=launchers):
                self.assertIn("whisper-ctranslate2", ap.prep_runtime_error())

    def test_editing_prompt_comes_from_the_newest_saved_editing_prompt_unwrapped(self):
        prompts = os.path.join(self.proj, "work", "prompts")
        write(os.path.join(prompts, "2026-12-11_211419.md"), '\n\n<pasted_content id="f7de">\n' + BODY + "\n</pasted_content>\n")
        write(os.path.join(prompts, "2026-12-11_211500.md"), "run autopilot on demo-video\n")      # a command
        write(os.path.join(prompts, "2026-12-11_211600.md"), "Another project. " * 40)            # not this one
        out = ap.prompt_from_log(self.proj)
        self.assertEqual(out, os.path.join(self.proj, "editing-prompt.md"))
        with open(out) as f:
            text = f.read()
        self.assertTrue(text.startswith("# Build: demo-video"))
        self.assertNotIn("pasted_content", text)

    def test_no_editing_prompt_saved_gives_none(self):
        write(os.path.join(self.proj, "work", "prompts", "a.md"), "hi\n")
        self.assertIsNone(ap.prompt_from_log(self.proj))


if __name__ == "__main__":
    unittest.main()
