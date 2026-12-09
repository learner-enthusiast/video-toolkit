---
name: motion-refs
description: Process the swipe file (motion-refs/): sync the inbox, fetch pending shots, write technique cards.
argument-hint: "[status | add <url> <range> [note] | retry <id> | redo <id>]"
disable-model-invocation: true
---

# Swipe file

Format and folder: `motion-refs/README.md`. The ledger, downloads and frames are one script, run from the toolkit root:
`vt-python tools/motion_refs/refs.py <command>`. It saves `refs.json` after every step, so a session that dies just runs again.

## Commands
| I type | You do |
|---|---|
| `/motion-refs status` | `refs.py status`. Report it. Stop. |
| `/motion-refs add <url> <range> [note]` | `refs.py add <url> <range> "<note>"`, report the new id. Stop. |
| `/motion-refs retry <id>` | `refs.py retry <id>`, then the full run for that id |
| `/motion-refs redo <id>` | `refs.py redo <id>`, then steps 3–5 for that id (frames present: no new download) |
| `/motion-refs` | the full run |

## Full run
1. **Sync and status first:** `refs.py status`. Print its `done N · pending N · failed N` line and the waiting list before anything else. A line it says it did NOT sync: show me why and carry on.
2. **Fetch**, one id at a time, in `refs.py next` order: `refs.py fetch <id>`. Run it directly (one command is cheaper than delegating, `pipeline/delegation.md`); use a background command when a video is long. It downloads only that section (≤ 1080p), writes `frames/<id>/key_*.jpg` and `strip_*.jpg`, and deletes the video. A failed link never stops the batch. A long video with no range splits into `auto` entries: run `next` again and fetch those too. Skip the fetch for an id already `fetched` with frames.
3. **Card:** spawn the `creative-director` subagent for **Job 3** with every `fetched` id (≤ 5 per spawn): each id's frames folder, url, range, note, title, `frames_30fps` and `strip_every`. It writes `motion-refs/cards/<id>.md` and returns, per card, `world`, `grammar row` and a one-line summary. You never write a card yourself and never open the frames.
4. **Record** each card: `refs.py card <id> --world "<World>" --grammar-row "<row>" --summary "<line>"` (it checks the card's headings).
5. **Index and commit:** `refs.py index`, then commit **only** `motion-refs/` (frames are gitignored; check `git status` shows none) with a message listing the new cards. Don't push unless I ask. Report counts, new cards, and failures with their reason.

## Rules
- Study only: a frame never goes into a video, a thumbnail, a doc or a commit.
- yt-dlp and ffmpeg are global CLIs. A missing yt-dlp: install it globally, never into the repo.
- Never re-download a `done` entry. Never delete or reorder my inbox lines.
