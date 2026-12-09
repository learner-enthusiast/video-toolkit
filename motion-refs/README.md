# Swipe file

Shots I like from pro videos, turned into technique cards the creative-director borrows from.

## Add shots
Edit `inbox.md` (any editor, or GitHub on a phone): one line per shot, any order, as many as you like.

```
https://youtu.be/xxxx | 01:12-01:20 | camera push along pipeline, packets
https://youtu.be/yyyy | 00:45-00:52
https://www.instagram.com/reel/zzzz
https://youtu.be/xxxx | 03:05-03:11 | morph from code to diagram
https://youtu.be/wwww | 01:12-01:20, 03:05-03:11 | two shots, one note
```
- `url | range | note`. The range and the note are optional. A shot is at most 2:59 (a whole reel).
- Two ranges of one video are two entries. The same link and range twice is one entry.
- **No range:** a video up to 2:59 is studied whole; a longer one gets up to 3 strong motion moments, added as `auto` entries. A reel over 30 s gets key frames about every 7 s and strip tiles spaced to fit 8 images (`strip_every` in `refs.json`), so give a short range when you want frame-level detail.

Or from the CLI: `/motion-refs add <url> <range> [note]`.

## Process
- `/motion-refs`: sync, show the status, process everything waiting, rebuild `index.md`, commit.
- `/motion-refs status`: sync and report only.
- `/motion-refs retry <id>` (a failed shot) · `/motion-refs redo <id>` (rewrite a card).

## Files
| File | What |
|---|---|
| `inbox.md` | my queue (I write it; synced lines get `✓ <id>`) |
| `refs.json` | the ledger, source of truth: `pending → fetched → carded → done`, or `failed` / `skipped` |
| `index.md` | generated status table and card list (grep it) |
| `cards/<id>.md` | one technique card per shot |
| `frames/<id>/` | key frames and motion strips, gitignored |

**Study only:** frames never go into a video, a thumbnail or a commit, and the downloaded video is deleted as soon as the frames are out. A card describes a technique; it never copies their brand, characters or artwork.
