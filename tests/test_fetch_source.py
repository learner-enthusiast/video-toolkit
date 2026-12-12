"""tools/fetch_source.py: downloads land only in a project's work/captures/downloads/ (autopilot issue #4)."""
import functools
import http.server
import json
import os
import subprocess
import tempfile
import threading
import unittest

from tests.tool_fixtures import REPO, tool


def run(*args):
    return subprocess.run(["python3", "-I", tool("fetch_source.py"), *args], capture_output=True, text=True, cwd=REPO)


class FetchSourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.served = tempfile.mkdtemp()
        with open(os.path.join(cls.served, "paper.pdf"), "wb") as f:
            f.write(b"%PDF-1.4 test\n")
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=cls.served)
        handler.log_message = lambda *a: None
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def project(self, td):
        p = os.path.join(td, "projects", "demo")
        os.makedirs(p)
        return p

    def test_saves_into_downloads_and_records_it(self):
        with tempfile.TemporaryDirectory() as td:
            p = self.project(td)
            r = run(p, f"{self.base}/paper.pdf")
            self.assertEqual(r.returncode, 0, r.stderr)
            saved = os.path.join(p, "work", "captures", "downloads", "paper.pdf")
            self.assertEqual(r.stdout.strip(), saved)
            with open(saved, "rb") as f:
                self.assertTrue(f.read().startswith(b"%PDF"))
            with open(os.path.join(os.path.dirname(saved), "index.json")) as f:
                index = json.load(f)
            self.assertEqual((index[0]["file"], index[0]["bytes"]), ("paper.pdf", 14))
            self.assertEqual(run(p, f"{self.base}/paper.pdf").returncode, 0)          # again: one index row
            with open(os.path.join(os.path.dirname(saved), "index.json")) as f:
                self.assertEqual(len(json.load(f)), 1)

    def test_refuses_anything_that_could_write_elsewhere(self):
        with tempfile.TemporaryDirectory() as td:
            p = self.project(td)
            for args in ((p, "file:///etc/passwd"), (p, f"{self.base}/paper.pdf", "--name", "../../x.pdf"),
                         (p, f"{self.base}/paper.pdf", "--name", "index.json"), (td, f"{self.base}/paper.pdf")):
                with self.subTest(args=args[1:]):
                    self.assertEqual(run(*args).returncode, 2)

    def test_a_refused_download_leaves_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            p = self.project(td)
            r = run(p, f"{self.base}/missing.pdf")
            self.assertEqual(r.returncode, 1)
            self.assertIn("HTTP 404", r.stderr)
            self.assertEqual(os.listdir(os.path.join(p, "work", "captures", "downloads")), [])


class SettingsAllowTest(unittest.TestCase):
    def test_headless_stages_may_search_and_fetch_but_not_curl(self):
        with open(os.path.join(REPO, ".claude", "settings.json")) as f:
            allow = json.load(f)["permissions"]["allow"]
        self.assertIn("WebSearch", allow)
        self.assertIn("WebFetch", allow)
        self.assertIn("Bash(python3 tools/*)", allow)       # covers tools/fetch_source.py
        self.assertFalse([a for a in allow if a.startswith(("Bash(curl", "Bash(wget"))])


if __name__ == "__main__":
    unittest.main()
