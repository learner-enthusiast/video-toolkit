import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

from tools import fetch_remote_skills as remote


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], cwd=cwd,
                          check=True, capture_output=True, text=True).stdout.strip()


class FetchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        up, self.root = os.path.join(tmp.name, "up"), os.path.join(tmp.name, "root")
        os.makedirs(os.path.join(up, "skills", "a"))
        os.makedirs(self.root)
        for rel, text in (("skills/a/SKILL.md", "a"), ("LICENSE", "MIT"), ("unwanted.md", "no")):
            with open(os.path.join(up, rel), "w") as f:
                f.write(text)
        git(up, "init", "-q")
        git(up, "add", "-A")
        git(up, "commit", "-qm", "x")
        self.item = {"name": "demo", "repo": up, "commit": git(up, "rev-parse", "HEAD"), "license": "MIT",
                     "target": "vendor/demo", "take": [{"from": "skills/a", "as": "a"},
                                                       {"from": "LICENSE", "as": "LICENSE"}]}
        with tempfile.TemporaryDirectory() as td:
            self.item["sha256"] = remote.tree_hash(self.item, remote.stage(self.item, td))
        self.skill = os.path.join(self.root, "vendor", "demo", "a", "SKILL.md")

    def run_main(self, *args, item=None):
        with open(os.path.join(self.root, remote.MANIFEST), "w") as f:
            json.dump({"items": [item or self.item]}, f)
        err = StringIO()
        with redirect_stdout(StringIO()), redirect_stderr(err):
            return remote.main(list(args), root=self.root), err.getvalue()

    def test_download_takes_only_the_listed_paths_and_reruns_offline(self):
        self.assertEqual(self.run_main("--check")[0], 1)
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "vendor", "demo"))), ["LICENSE", "a"])
        self.assertEqual(self.run_main(item={**self.item, "repo": "/nowhere"})[0], 0)

    def test_local_edits_are_kept_unless_forced(self):
        self.run_main()
        with open(self.skill, "w") as f:
            f.write("edited")
        code, err = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("FAILED demo", err)
        with open(self.skill) as f:
            self.assertEqual(f.read(), "edited")
        self.assertEqual(self.run_main("--force")[0], 0)

    def test_failures_name_the_item(self):
        for broken in ({"repo": "/nowhere"}, {"sha256": "0" * 64}, {"target": "../outside"}):
            with self.subTest(broken=broken):
                code, err = self.run_main(item={**self.item, **broken})
                self.assertEqual(code, 1)
                self.assertIn("FAILED demo", err)
                self.assertFalse(os.path.exists(self.skill))


class ManifestTest(unittest.TestCase):
    def test_every_downloaded_path_is_gitignored_and_untracked(self):
        for item in remote.load(remote.TOOLKIT):
            self.assertRegex(item["commit"], r"^[0-9a-f]{40}$")
            self.assertRegex(item["sha256"], r"^[0-9a-f]{64}$")
            for _, dest in remote.destinations(item, remote.TOOLKIT):
                rel = os.path.relpath(dest, remote.TOOLKIT)
                with self.subTest(path=rel):
                    probe = rel if os.path.splitext(rel)[1] else rel + "/x"
                    self.assertEqual(subprocess.run(["git", "check-ignore", "-q", "--no-index", probe],
                                                    cwd=remote.TOOLKIT).returncode, 0)
                    self.assertEqual(git(remote.TOOLKIT, "ls-files", "--", rel), "")
