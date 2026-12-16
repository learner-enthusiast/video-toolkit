import json
import os
import subprocess
import sys
import tempfile
import unittest

from tools.hooks.read_guard import blocked_reason

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HOOK = os.path.join(REPO, "tools", "hooks", "read_guard.py")


class ReadGuardTest(unittest.TestCase):
    def test_blocked_paths(self):
        for path in (
            "icons/icons.md", "components/index-full.md",
            "projects/demo/raw/take.txt", "projects/pl/01-ep/raw/a/b.jpg",
            "projects/demo/work/remotion/node_modules/remotion/index.d.ts", "node_modules/x.js",
            "projects/demo/out/final.MP4", "a/b.mov", "projects/demo/work/audio/clean.wav",
            os.path.join(REPO, "icons", "icons.md"),
        ):
            with self.subTest(path=path):
                self.assertIsNotNone(blocked_reason(path, REPO))

    def test_allowed_paths(self):
        for path in (
            "components/index.md", "components/specs/Counter.md", "brand.md",
            "projects/demo/work/storyboard.md", "projects/demo/work/inspect/contact_sheet.jpg",
            "projects/demo/assets/shot.png", "/etc/hostname",
        ):
            with self.subTest(path=path):
                self.assertIsNone(blocked_reason(path, REPO))

    def test_small_ranged_read_of_lookup_tables_allows_edits(self):
        self.assertIsNone(blocked_reason("icons/icons.md", REPO, limit=40))
        self.assertIsNone(blocked_reason("components/index-full.md", REPO, limit=1))
        for limit in (41, 2000, 0, None, "10"):
            self.assertIsNotNone(blocked_reason("icons/icons.md", REPO, limit=limit))
        # A range never unlocks media or raw footage.
        self.assertIsNotNone(blocked_reason("projects/demo/raw/notes.md", REPO, limit=1))

    def test_symlink_to_a_blocked_file(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "icons"))
            os.makedirs(os.path.join(td, "public"))
            open(os.path.join(td, "icons", "icons.md"), "w").close()
            os.symlink("../icons", os.path.join(td, "public", "icons"))
            self.assertIsNotNone(blocked_reason("public/icons/icons.md", td))

    def run_hook(self, payload):
        return subprocess.run(
            [sys.executable, HOOK], input=payload, capture_output=True, text=True, timeout=20,
            env={**os.environ, "CLAUDE_PROJECT_DIR": REPO},
        )

    def test_hook_exit_codes(self):
        def call(tool, path):
            return self.run_hook(json.dumps({"tool_name": tool, "tool_input": {"file_path": path}}))

        blocked = call("Read", "icons/icons.md")
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("grep -i", blocked.stderr)
        self.assertEqual(call("Read", "brand.md").returncode, 0)
        self.assertEqual(call("Edit", "icons/icons.md").returncode, 0)
        self.assertEqual(self.run_hook("not json").returncode, 0)  # fails open

    def test_made_images_stay_out_of_the_main_session(self):
        def read(path, **extra):
            return self.run_hook(json.dumps({"tool_name": "Read", "tool_input": {"file_path": path}, **extra}))

        for path in ("projects/demo/work/qa/stills/f1208.png", "projects/demo/work/captures/contact.png",
                     "projects/series/01-x/work/qa/sheet_01.JPG", "projects/demo/out/thumbnail/thumb_a.png"):
            r = read(path)
            self.assertEqual(r.returncode, 2, path)
            self.assertIn("vision-qa", r.stderr)
            self.assertEqual(read(path, agent_id="a1", agent_type="vision-qa").returncode, 0, path)
        for path in ("projects/demo/assets/reference.png", "components/specs/preview.png",
                     "projects/demo/work/qa/fill_check.json", "projects/demo/work/captures/S2-a.boxes.json"):
            self.assertEqual(read(path).returncode, 0, path)


class StoryboardScenesTest(unittest.TestCase):
    REVIEW = "# Storyboard\n\n## Review\nB01 · FULL\n"

    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = td.name

    def put(self, name, text=""):
        path = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def project(self, name, board=REVIEW, log="# log\n"):
        self.put(f"{name}/work/storyboard.md", board)
        self.put(f"{name}/log.md", log)
        return name

    def write(self, path, tool="Write"):
        payload = {"tool_name": tool, "tool_input": {"file_path": path}}
        return subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True, text=True,
                              env={**os.environ, "CLAUDE_PROJECT_DIR": self.root})

    def test_scenes_are_blocked_until_the_approval(self):
        for name in ("projects/demo", "projects/series/02-ep"):
            self.project(name)
            for tool in ("Write", "Edit"):
                r = self.write(f"{name}/work/remotion/src/scenes/B01.tsx", tool)
                self.assertEqual(r.returncode, 2, name)
                self.assertIn("storyboard not approved: yield GATE storyboard work/storyboard.md", r.stderr)

    def test_timeline_captions_library_and_storyboard_stay_writable(self):
        self.project("projects/demo")
        for path in ("work/remotion/public/data/timeline.json", "work/transcript/caption_text.md",
                     "work/storyboard.md", "work/remotion/src/shared/Stamp/Stamp.tsx"):
            self.assertEqual(self.write(f"projects/demo/{path}").returncode, 0, path)

    def test_approved(self):
        self.project("projects/demo", log="**Approval:** storyboard=approved\n")
        self.assertEqual(self.write("projects/demo/work/remotion/src/Main.tsx").returncode, 0)

    def test_a_later_pending_line_blocks_again(self):
        self.project("projects/demo", log="**Approval:** storyboard=approved\n**Approval:** storyboard=pending\n")
        self.assertEqual(self.write("projects/demo/work/remotion/src/Main.tsx").returncode, 2)

    def test_old_format_or_no_storyboard(self):
        self.project("projects/old", board="# Storyboard\n| B01 |\n")
        self.put("projects/none/log.md", "# log\n")
        for name in ("projects/old", "projects/none"):
            self.assertEqual(self.write(f"{name}/work/remotion/src/Main.tsx").returncode, 0, name)

    def test_a_hindi_twin_is_never_blocked(self):
        self.project("projects/demo")
        self.project("projects/demo-hi")
        os.makedirs(os.path.join(self.root, "projects/demo/work/remotion/src"))
        os.makedirs(os.path.join(self.root, "projects/demo-hi/work/remotion"))
        os.symlink(os.path.join(self.root, "projects/demo/work/remotion/src"),
                   os.path.join(self.root, "projects/demo-hi/work/remotion/src"))
        self.assertEqual(self.write("projects/demo-hi/work/remotion/src/Main.tsx").returncode, 0)


class SettingsTest(unittest.TestCase):
    def test_shell_lookups_are_not_denied(self):
        """A Read deny rule also blocks Bash commands naming the file, so only the
        Read-only hook may cover files that the toolkit greps, probes or copies."""
        with open(os.path.join(REPO, ".claude", "settings.json")) as f:
            settings = json.load(f)
        denied = " ".join(settings["permissions"]["deny"])
        for needle in ("icons.md", "index-full", "raw", "node_modules", ".mp4", ".mov", ".wav"):
            self.assertNotIn(needle, denied)
        self.assertIn("Bash(grep:*)", settings["permissions"]["allow"])
        hooks = settings["hooks"]
        self.assertEqual(hooks["PreToolUse"][0]["matcher"], "Read")
        self.assertIn("read_guard.py", hooks["PreToolUse"][0]["hooks"][0]["command"])
        self.assertIn("session_brief.py", hooks["SessionStart"][0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
