---
name: hindi-twin
description: Make the Hindi twin of a delivered English reel with the same composition (Hindi voice, face footage, cue times and tool-made Roman Hindi captions).
argument-hint: <english-project-name>
disable-model-invocation: true
---

# Hindi twin

Follow `pipeline/hindi-twin.md`; read only the section for the current session. Opener, close, pace, length and loudness: `CLAUDE.md` → House numbers.

1. The twin is `projects/<name>-hi/`. If it doesn't exist, create it (`tools/twin/new_twin.py`).
2. **Run the gate first** (`tools/twin/gate.py`). If it refuses, stop and report the reasons. Nothing else runs.
3. Two sessions: **H1 · Prep + Cut** (ends at the **rough-cut gate**: script match passes → go on, fails → wait for my OK; autopilot: auto-OK after 3 min) and **H2 · Map, render, deliver** (only after `rough_cut=approved` is in the twin's `log.md`).
4. Music is inherited from the English video (`pipeline/music.md`).
5. Never write or edit caption text, transliterations or dictionary entries; run the tools and report what they flag.
6. Never run `/carousel` or social-copy steps: a twin ships exactly four files.
7. Brand: the prompt's optional `Hindi brand:` line (absent: the English brand) covers the whole Hindi video. Same brand: reuse the English thumbnail. Different: the English project gets `out/thumbnail/english/` + `hindi/` (`pipeline/thumbnail.md`, Hindi twin covers). The four deliverables go to the English `out/` with `-hindi` names.
8. Log every turn (`pipeline/project-log.md`).
