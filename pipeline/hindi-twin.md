# Hindi twin

**Goal:** the Hindi version of a delivered English video, made from the **same composition**: same slides, components, English on-screen text, layout states and sound design. Only the voice, the face footage, the cue times and the captions change. Captions are Roman Hindi made by tools; Claude never writes or edits caption text, transliterations or dictionary entries.

**Brand:** the optional `Hindi brand: <1|2|3|4>` line of the editing prompt (absent: the English brand). It applies to the whole Hindi video, graphics and covers; `save_hindi_script.py` keeps the line in the twin's `script.md`.

**Rules that stay the same:** `CLAUDE.md` (House numbers: opener, close, pauses, length ≤ 2:59, loudness), the voice-cleaning gate, the rough-cut stop, and a fresh final visual QA.

**Deliverables, exactly four,** in the **English** project's `out/` (`<stem>` = the English main's name): `<stem>-hindi_9x16.mp4` + `.srt` and `<stem>-hindi_trailer_9x16.mp4` + `.srt`. The twin's own `out/` stays empty. Never overwrite a file the twin didn't write: the tools stop, and you tell me. `vt-python tools/twin/outputs.py <twin>` prints the paths. **No** social JSON, thumbnail, carousel, ChatGPT kit or new components: never run `/carousel` or the social-copy steps. The English thumbnail is reused when the brands match; a different Hindi brand uses `out/thumbnail/english/` + `hindi/` (`pipeline/thumbnail.md`).

Tool paths are relative to the toolkit root; commands run from the twin's `work/` unless shown otherwise.

## Setup
- Project: `projects/<name>-hi/` (playlist: `projects/<playlist>/<NN>-<topic>-hi/`), from `vt-python tools/twin/new_twin.py projects/<name>` (or `/new-video <name>-hi --twin-of <name>`). The Hindi recording goes in its own `raw/`.
- Script: the English prompt's `# Hindi script` section is saved during the English Prep with `tools/twin/save_hindi_script.py` (nothing else happens then). A separate Hindi prompt (`templates/editing-prompt-hindi.md`) is saved the same way.
- **Gate:** `vt-python tools/twin/gate.py projects/<name>-hi` must exit 0 before anything else. It needs the English final approval and a passed final QA in its `log.md`, the delivered main, named cues, a trailer that reads `trailer_ranges.json`, and every cue's beat in the Hindi script. If it refuses, stop and tell me why.

## H1 · Prep + Cut (`project_state.py set-stage <twin> cut`)
1. Probe, then the voice-cleaning gate (`pipeline/voice-cleaning.md`, no exceptions). Copy the English `work/config/grade.json`, if it has one, and apply it to the working copy; if it has none, say so.
2. Screenshots: reuse the source project's `work/captures/`; never re-capture. Source transcript: `tools/captions/transcribe.py .. <cleaned WAV> --out-dir transcript/hi/source --language hi -- <flags, pipeline/transcribe.md>`, then `tools/captions/hindi_captions.py --romanize-only --heard transcript/hi/source/<file>.json` for a readable copy.
3. Take selection per beat (`/cut-video` rules and `pipeline/take-selection.md`: last clean take, House numbers length steps, never cut a Hindi line). English MFA and the English CTC tools don't apply: take word edges from `gpu-run vt-python tools/captions/align_mms.py` and the energy envelope, then `tools/cut/build_edl.py`, `nudge_edges.py`, `render_cut.py <K>`. The Hindi script uses the same teleprompter marks: `tools/script_marks.py ../script.md` lists the `//` beats; give each a `long_before` `[t, gap]` at the House numbers beat pause (short silence: `hold_inserts`). Power words highlight themselves.
4. Captions on the cut voice: `transcribe.py ... --out-dir transcript/hi/cut --language hi`, then `tools/captions/hindi_captions.py --script ../script.md --heard transcript/hi/cut/voice.json --wav audio/voice.wav`. Read its summary; exit 2 means a word has no romanization: stop and tell me.
5. `tools/captions/build_timeline.py transcript/words_aligned.json <K> --display captions/hi-display.json` (highlights and first/last-word energy `pins` in `work/config/build_timeline.json`). `retime_onsets.py` and `fix_starts.py` correct the English aligner: don't run them.
6. Rough cut (to the twin's `work/roughcut_preview.mp4`), measured length and speed-up. The handoff lists every flagged word from `captions/hi-report.json` (beat, time, kind). **Stop for my OK.**

## H2 · Map, render, deliver (`set-stage <twin> deliver`)
1. `tools/twin/setup_remotion.py projects/<name>-hi` (links the English `src/`, `scripts/`, config and `node_modules`; own `public/`; `.env` is linked when the brands match, else the twin's own with `REMOTION_BRAND=<Hindi brand>`). Put the Hindi `main.mp4`, `voice.wav` and `backdrop.jpg` in `work/remotion/public/`.
2. `tools/twin/map_cues.py` (cue times; read the report), then `tools/twin/trailer_ranges.py` (the Hindi 60-second cut, else the English trailer's beats).
3. Recomputed for the new footage: face track (`tools/compose/face_track.py clips/main.mp4 remotion/public/data/face.json`); jump-cut framing follows the Hindi segments; punch-ins follow the mapped cues (a composition that reads a punch map from `public/data/` gets a new one with `/add-zooms` on the Hindi emphasis words, else its audio-energy picks); SFX and mix with `tools/compose/export_sfx.sh`. Music: run `tools/music/pick.py <twin>` first; the twin inherits the English track and mix values (`pipeline/music.md`).
   The hook keeps its English graphic; only its cue frames move (`pipeline/hook.md`).
4. A Hindi beat that needs a visual change: **stop and tell me.** It is fixed in English and both render again. Never edit the linked code.
5. Checks before rendering: `npx tsc --noEmit` (in `work/remotion/`) and stills only for flagged beats (`still_frames` in `twin/map-report.json`), judged by `vision-qa`. With a different Hindi brand, also stills of the beats with the densest graphics, then `tools/twin/outputs.py <twin> split-covers` (tell me if it moved anything) and the Hindi covers (`pipeline/thumbnail.md`, Hindi twin covers).
6. Render with `tools/jobs/render_chain.sh` in a batch; SRTs with `tools/captions/make_srt.py --trailer-ranges audio/trailer_ranges.json`. For a twin both write to the English `out/` themselves: pass no `--out`, set no `out_dir`.
7. QA, same bar as English (`pipeline/qa.md`): `vt-python tools/validate/vt_validate.py projects/<name>-hi --check twin --check stage` (toolkit root), loudness and sync, caption checks, `tools/qa/voice_over_music.py <twin> <video>` on both videos when there is music, then the **fresh** `--thorough` inspect of both videos, never from cache: `gpu-run vt-python tools/inspect/video_inspect.py <english>/out/<stem>-hindi_9x16.mp4 --thorough --language hi --captions remotion/public/data/timeline.json` (trailer: add `--caption-ranges audio/trailer_ranges.json`), judged by `vision-qa`. `tools/twin/setup_remotion.py <twin> --verify` must pass.
8. `project_state.py record-final-qa <twin> pass|fail`, then `vt_log.py record <twin> --stage deliver`. Compare costs: `vt-python tools/vt_log.py compare projects/<name> projects/<name>-hi --side-by-side`.

**Gotchas**
- Never resolve the twin's links to real paths (webpack `symlinks: false`, `--preserve-symlinks`), or the English code reads English timings.
- Remotion doesn't serve linked files in `public/`: the setup tool copies them and links only folders.
- A twin writes into the English project only its four `-hindi` files in `out/` and, with a different brand, `out/thumbnail/english/` + `hindi/`.
- A twin delivered before this layout: `tools/twin/move_outputs.py <twin>` (dry run; `--apply` only on my OK).
- Write numbers in the Hindi script as spoken ("teen sau"); the tools show digits. A lone "ek" or "do" stays a word.
- Anchor a cue in the script when relative timing would miss its word; `map-report.json` shows each cue's source.
- A script word heard as two words, or an extra word before a skipped one, doubled or moved captions: fixed by `absorb`/`place_adlibs`; still read every beat once (`nearest-drivers-hi`).
- Every full Whisper pass can hide a retake: CTC-less here, so check words > 1.5 s and scan the cut voice in 3.5–8 s chunks before the checkpoint (SDAI #13).
- A sped Hindi cut: render `main.mp4` from `graded.mp4` at that speed, then set each segment's `srcIn/srcOut` to its `from/to`; check sync with a timeline copy at `k` 1.
- `trailer_ranges.py` writes no `speed` and can't read a `§` beat list (it takes the English beats): check the lines, then add `speed` (cap 1.2x) before `export_sfx.sh`.
- English numbers come back as digits, split or wrong ("1,008,000"): the tool joins and repairs them; verify every flagged `check` number against the script.
- A Hindi recording can hold a spoken line the script left out (a series tag the prompt dropped): cut it, tell me. Check the first 30 s of the source passes against the script.
- A `//` beat shorter than 0.4 s: `scripts/holds.py` pads room tone and holds the picture; mark those segments `hold` in the timeline so the zoom doesn't flip. Re-time heard words if a hold changes.
- Trial caption runs: `--no-learn` (or `git checkout` `romanization.json`), so counts stay true.
- A trailer join showing a missing beat's card: anchor the cue, cut the range on the word (`min(last word+4, next key−10)`), re-render.
- `voice_over_music` clarity can FAIL on spelling (100/सौ) or a dropped stretch of the mix pass; test the window on voice, mix and mp4 before judging, and report the tool's verdict as it is.
- The gate counts string-arg `at('…')`/`end('…')` calls in the English `src/`: name your own helpers anything else (`segOf`).
- A twin has no hold inserts: scenes read `HOLDS[i]?.from` with a cue fallback.
- Sped trailer: `scripts/export_cues.ts` writes the plan's `TRAILER_SPEED` into `trailer_ranges.json`; SFX times ÷ speed, or `-shortest` cuts audio.
- Pre-sped `main.mp4`: set timeline `k` 1 (`picture_segments.py`), else it is sped twice (SDAI #14).
- Anchors keep English cue order in a beat (else the render throws); recheck red punches stay ≤ 2 s.
- Copy English `config/hook.json` into the twin (not linked; SDAI #15).
- No Hindi cut at a trailer range's `cutBefore` sentence: add a segment edge (`picture_segments.py`).
- Whisper can swallow 20+ s into one long segment (VAD pass too): re-transcribe any segment > 14 s alone and merge (`amazon-ergo-hi/work/scripts/hi_win.py`) before `hindi_captions.py`.
- The English `src` imports `../../captures/*.boxes.json`: symlink the twin's `work/captures` to the English project's, or the bundle fails in 10 s.
