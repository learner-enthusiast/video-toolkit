# Hindi twin

**Goal:** the Hindi version of a delivered English video, made from the **same composition**: same slides, components, English on-screen text, layout states and sound design. Only the voice, the face footage, the cue times and the captions change. Captions are Roman Hindi made by tools; Claude never writes or edits caption text, transliterations or dictionary entries.

**Brand:** the optional `Hindi brand: <1|2|3|4>` line of the editing prompt (absent: the English brand). It applies to the whole Hindi video, graphics and covers; `save_hindi_script.py` keeps the line in the twin's `script.md`.

**Rules that stay the same:** `CLAUDE.md` (House numbers: opener, close, pauses, length ≤ 2:59, loudness), the voice-cleaning gate, the rough-cut gate, and a fresh final visual QA.

**Deliverables, exactly four,** in the **English** project's `out/` (`<stem>` = the English main's name): `<stem>-hindi_9x16.mp4` + `.srt` and `<stem>-hindi_trailer_9x16.mp4` + `.srt`. The twin's own `out/` holds only `roughcut_preview.mp4`, the sync reference. Never overwrite a file the twin didn't write: the tools stop, and you tell me. `vt-python tools/twin/outputs.py <twin>` prints the paths. **No** social JSON, thumbnail, carousel, ChatGPT kit or new components: never run `/carousel` or the social-copy steps. The English thumbnail is reused when the brands match; a different Hindi brand uses `out/thumbnail/english/` + `hindi/` (`pipeline/thumbnail.md`).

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
6. Rough cut (to the twin's `out/roughcut_preview.mp4`), measured length and speed-up; then `tools/cut/check_cut.py` must pass. The handoff lists every flagged word from `captions/hi-report.json` (beat, time, kind). Then the rough-cut gate, on the romanized cut transcript.

## H2 · Map, render, deliver (`set-stage <twin> deliver`)
1. `tools/twin/setup_remotion.py projects/<name>-hi` (links the English `src/`, `scripts/`, config and `node_modules`; own `public/`; `.env` is linked when the brands match, else the twin's own with `REMOTION_BRAND=<Hindi brand>`). Put the Hindi `main.mp4`, `main_last.png`, `voice.wav` and `backdrop.jpg` in `work/remotion/public/` (**The plate**, below).
2. `tools/twin/map_cues.py` (cue times; read the report; a beat Hindi leaves out needs a `**Skipped beats:** B08` script line), then `tools/twin/trailer_ranges.py` (the Hindi 60-second cut, else the English trailer's beats).
3. Recomputed for the new footage: face track on the plate (`tools/compose/face_track.py remotion/public/main.mp4 remotion/public/data/face.json`); jump-cut framing follows the Hindi segments; punch-ins follow the mapped cues (a composition that reads a punch map from `public/data/` gets a new one with `/add-zooms` on the Hindi emphasis words, else its audio-energy picks); SFX and mix with `tools/compose/export_sfx.sh`. Music: run `tools/music/pick.py <twin>` first; the twin inherits the English track and mix values (`pipeline/music.md`).
   The hook keeps its English graphic; only its cue frames move (`pipeline/hook.md`).
4. A Hindi beat that needs a visual change: keep the English visual, flag it and go on. Never edit the linked code.
5. Checks before rendering: `npx tsc --noEmit` (in `work/remotion/`) and stills only for flagged beats (`still_frames` in `twin/map-report.json`), judged by `vision-qa`. With a different Hindi brand, also stills of the beats with the densest graphics, then `tools/twin/outputs.py <twin> split-covers` (tell me if it moved anything) and the Hindi covers (`pipeline/thumbnail.md`, Hindi twin covers).
6. Render with `tools/jobs/render_chain.sh` in a batch; SRTs with `tools/captions/make_srt.py --trailer-ranges audio/trailer_ranges.json`. For a twin both write to the English `out/` themselves: pass no `--out`, set no `out_dir`.
7. QA, same bar as English (`pipeline/qa.md`): `vt-python tools/validate/vt_validate.py projects/<name>-hi --check twin --check stage` (toolkit root), loudness, **sync** (`vt-python tools/qa/av_sync.py --project <twin>`: both videos against the twin's `out/roughcut_preview.mp4`; a FAIL blocks delivery), caption checks, `tools/qa/voice_over_music.py <twin> <video>` on both videos when there is music, then the **fresh** `--thorough` inspect of both videos, never from cache: `gpu-run vt-python tools/video_inspect/video_inspect.py <english>/out/<stem>-hindi_9x16.mp4 --thorough --language hi --captions remotion/public/data/timeline.json` (trailer: add `--caption-ranges audio/trailer_ranges.json`), judged by `vision-qa`. `tools/twin/setup_remotion.py <twin> --verify` must pass.
8. `project_state.py record-final-qa <twin> pass|fail`, then `vt_log.py record <twin> --stage deliver`. Costs: `vt_log.py compare <english> <twin> --side-by-side`.

## The plate
`public/main.mp4` is the Hindi cut, **already cut, held and sped**: `Head` plays it from frame 0 at rate 1, never sought by `srcIn`. From the twin's `work/`, on the graded 30 fps copy (redo after any re-cut):
```
sed 's/scale=720:1280/scale=1080:1920/' scripts/preview.fg > scripts/picture.fg
gpu-run ffmpeg -nostdin -v error -y -i <graded.mp4> -filter_complex_script scripts/picture.fg -map '[vout]' -c:v h264_nvenc -cq 17 -b:v 0 -g 15 -pix_fmt yuv420p -an remotion/public/main.mp4
ffmpeg -nostdin -v error -y -sseof -1 -i remotion/public/main.mp4 -update 1 remotion/public/main_last.png
```
`main_last.png` (last frame) is the end hold. If older linked code still seeks by `srcIn`, don't edit it: in the twin's timeline set `srcIn/srcOut` = `from/to`, `k` = 1.

**Gotchas**
- Never resolve the twin's links to real paths (webpack `symlinks: false`, `--preserve-symlinks`), or the English code reads English timings.
- Old-layout twin: `tools/twin/move_outputs.py <twin>` (dry run; `--apply` only on my OK).
- Write script numbers as spoken ("teen sau"); tools show digits (a lone "ek"/"do" stays a word).
- Anchor a cue when relative timing would miss its word (`map-report.json` shows sources).
- Read every caption beat once: split or extra heard words have doubled or moved captions (`nearest-drivers-hi`).
- A full Whisper pass can hide a retake and there is no CTC here: check words > 1.5 s and scan the cut voice in 3.5–8 s chunks before the checkpoint (SDAI #13).
- `trailer_ranges.py` writes no `speed` and can't read a `§` beat list (it takes the English beats): check the lines, then add `speed` (cap 1.2x) before `export_sfx.sh`.
- Numbers come back split or wrong: verify every flagged `check` number against the script.
- A recording can hold a line the script dropped (a series tag): cut it, tell me. Check the first 30 s against the script.
- A short `//` beat: `render_cut.py --topup`; re-time heard words if a hold changes.
- A trailer join showing a missing beat's card: anchor the cue, cut the range on the word (`min(last word+4, next key−10)`).
- `voice_over_music` clarity can FAIL on spelling (100/सौ) or a dropped stretch: test the window on voice, mix and mp4; report the verdict as it is.
- The gate counts `at('…')`/`end('…')` calls in the English `src/`: name other helpers differently (`segOf`).
- A twin has no hold inserts: scenes read `HOLDS[i]?.from` with a cue fallback.
- Sped trailer: `export_cues.ts` writes `TRAILER_SPEED` to `trailer_ranges.json`; SFX times ÷ speed, or `-shortest` cuts audio.
- Anchors keep English cue order in a beat (else the render throws); recheck red punches stay ≤ 2 s.
- Copy English `config/hook.json` into the twin (SDAI #15).
- No Hindi cut at a trailer range's `cutBefore` sentence: add a segment edge (`picture_segments.py`).
