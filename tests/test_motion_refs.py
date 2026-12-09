"""The swipe-file ledger (tools/motion_refs/refs.py). No network: downloads are faked with an ffmpeg test pattern."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from tools.motion_refs import refs

INBOX = """# Inbox
<!-- https://youtu.be/ignored | 00:01-00:02 -->
```
https://youtu.be/fenced | 00:01-00:02
```
https://youtu.be/abc?si=track | 01:12-01:20 | camera push, packets
- https://www.youtube.com/watch?v=abc | 03:05-03:11, 72-80 | morph
https://www.instagram.com/reel/zzz/            ← no range = whole reel
https://youtu.be/bad | 00:09-00:02
just a note to myself
"""


class ParseTest(unittest.TestCase):
    def test_urls_ranges_and_notes(self):
        url, ranges, note = refs.parse_line("https://youtu.be/abc | 1:12-1:20 | camera push")
        self.assertEqual((url, ranges, note), ("https://youtu.be/abc", ["01:12-01:20"], "camera push"))
        self.assertEqual(refs.parse_line("https://youtu.be/abc 00:45-00:52 packets")[1:], (["00:45-00:52"], "packets"))
        self.assertEqual(refs.parse_line("https://youtu.be/abc | a nice morph")[1:], ([""], "a nice morph"))
        self.assertIsNone(refs.parse_line("no link here"))

    def test_bad_ranges_are_rejected(self):
        for bad in ("00:09-00:02", "00:00-03:00", "9-x"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                refs.parse_range(bad)

    def test_the_same_video_has_one_url(self):
        same = {refs.normalise_url(u) for u in (
            "https://youtu.be/abc?si=1", "https://www.youtube.com/watch?v=abc&t=30s", "https://m.youtube.com/shorts/abc")}
        self.assertEqual(same, {"https://youtu.be/abc"})
        self.assertEqual(refs.source_of("https://instagram.com/reel/x"), "instagram")
        self.assertEqual(refs.source_of("https://x.com/a/status/1"), "x")


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        with open(os.path.join(self.root, "inbox.md"), "w", encoding="utf-8") as f:
            f.write(INBOX)

    def inbox(self):
        with open(os.path.join(self.root, "inbox.md"), encoding="utf-8") as f:
            return f.read()

    def test_sync_adds_ticks_dedupes_and_keeps_every_line(self):
        report = refs.Ledger(self.root).sync()
        shots = refs.Ledger(self.root).shots
        # 72-80 is 01:12-01:20 again: a duplicate of the first line
        self.assertEqual([s["range"] for s in shots], ["01:12-01:20", "03:05-03:11", ""])
        self.assertTrue(any(r.startswith("duplicate") for r in report))
        self.assertTrue(any("NOT synced" in r for r in report))
        self.assertEqual({s["status"] for s in shots}, {"pending"})
        after = self.inbox()
        self.assertEqual(len(after.split("\n")), len(INBOX.split("\n")))
        self.assertEqual(sum("✓" in line for line in after.split("\n")), 3)
        # a second sync changes nothing
        again = refs.Ledger(self.root).sync()
        self.assertEqual(self.inbox(), after)
        self.assertTrue(all("NOT synced" in r for r in again))

    def test_counts_line(self):
        ledger = refs.Ledger(self.root)
        ledger.sync()
        self.assertEqual(ledger.counts(), "done 0 · pending 3 · failed 0")

    def test_add_from_the_cli(self):
        refs.main(["--root", self.root, "add", "https://youtu.be/new", "00:01-00:05", "whip", "pan"])
        shot = refs.Ledger(self.root).shots[-1]
        self.assertEqual((shot["url"], shot["range"], shot["note"]), ("https://youtu.be/new", "00:01-00:05", "whip pan"))

    def fake_download(self, url, rng, out_dir, max_height=1080):
        path = os.path.join(out_dir, "clip.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x568:rate=30:duration=3", "-pix_fmt", "yuv420p", path], check=True)
        return path

    def test_fetch_keeps_only_frames_then_card_and_index(self):
        ledger = refs.Ledger(self.root)
        ledger.sync()
        sid = ledger.shots[0]["id"]
        meta = {"title": "A video", "channel": "Someone", "duration": 600}
        with mock.patch.object(refs, "probe_remote", return_value=meta), mock.patch.object(refs, "download", self.fake_download):
            refs.fetch(ledger, sid)
        shot = refs.Ledger(self.root).need(sid)
        self.assertEqual((shot["status"], shot["title"], shot["frames_30fps"]), ("fetched", "A video", 90))
        files = sorted(os.listdir(os.path.join(self.root, "frames", sid)))
        self.assertEqual(sum(f.startswith("key_") for f in files), 8)
        self.assertIn("strip_01.jpg", files)
        self.assertEqual([f for f in files if not f.endswith(".jpg")], [])

        os.makedirs(os.path.join(self.root, "cards"))
        card_path = os.path.join(self.root, "cards", f"{sid}.md")
        with open(card_path, "w", encoding="utf-8") as f:
            f.write("## What moves\n")
        with self.assertRaises(SystemExit):
            refs.card(ledger, sid, "SystemCanvas", "data moves", "packets")
        with open(card_path, "w", encoding="utf-8") as f:
            f.write("\n".join(refs.CARD_HEADINGS))
        refs.card(ledger, sid, "SystemCanvas", "data moves", "packets a | b")
        text = refs.index(ledger)
        self.assertEqual(ledger.need(sid)["status"], "done")
        self.assertIn(f"`{sid}` · world: SystemCanvas · row: data moves · packets a / b", text)
        with self.assertRaises(SystemExit):
            refs.fetch(ledger, sid)  # a done entry is never downloaded again

    def test_failures_are_recorded_and_stop_after_three_tries(self):
        ledger = refs.Ledger(self.root)
        ledger.sync()
        sid = ledger.shots[0]["id"]
        with mock.patch.object(refs, "probe_remote", side_effect=refs.FetchError("HTTP Error 500")):
            for _ in range(3):
                refs.fetch(ledger, sid)
        shot = refs.Ledger(self.root).need(sid)
        self.assertEqual((shot["status"], shot["attempts"], shot["error"]), ("failed", 3, "HTTP Error 500"))
        self.assertNotIn(sid, [s["id"] for s in ledger.queue()])
        self.assertFalse(os.path.exists(os.path.join(self.root, "frames", sid)))
        refs.main(["--root", self.root, "retry", sid])
        self.assertEqual(refs.Ledger(self.root).need(sid)["status"], "pending")

    def test_a_private_video_is_skipped(self):
        ledger = refs.Ledger(self.root)
        ledger.sync()
        sid = ledger.shots[0]["id"]
        with mock.patch.object(refs, "probe_remote", side_effect=refs.FetchError("ERROR: Private video")):
            refs.fetch(ledger, sid)
        self.assertEqual(ledger.need(sid)["status"], "skipped")

    def test_a_long_video_without_a_range_becomes_auto_shots(self):
        ledger = refs.Ledger(self.root)
        ledger.sync()
        parent = ledger.shots[2]["id"]
        meta = {"title": "Long", "channel": "C", "duration": 300}
        with mock.patch.object(refs, "probe_remote", return_value=meta), \
                mock.patch.object(refs, "download", return_value="low.mp4"), \
                mock.patch.object(refs, "video_seconds", return_value=300.0), \
                mock.patch.object(refs, "scene_times", return_value=[(10, .5), (11, .4), (100, .6), (200, .3), (250, .2)]):
            refs.fetch(ledger, parent)
        auto = [s for s in refs.Ledger(self.root).shots if s.get("auto")]
        self.assertEqual(len(auto), 3)
        self.assertEqual(ledger.need(parent)["status"], "skipped")
        self.assertEqual(auto[0]["range"], "00:08-00:14")


class RepoFolderTest(unittest.TestCase):
    def test_frames_are_ignored_and_the_ledger_is_not(self):
        ignored = lambda p: subprocess.run(["git", "check-ignore", "-q", p]).returncode == 0
        self.assertTrue(ignored("motion-refs/frames/abc/key_01.jpg"))
        for tracked in ("motion-refs/inbox.md", "motion-refs/refs.json", "motion-refs/cards/abc.md"):
            self.assertFalse(ignored(tracked), tracked)


if __name__ == "__main__":
    unittest.main()
