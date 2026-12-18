# Video inspect: report and flags

The `report.json` fields and every flag type written by `tools/video_inspect/video_inspect.py` (`pipeline/video-inspect.md`).

**report.json** (compact JSON, no indent)
- `summary`: duration, resolution, fps, LUFS/TP/LRA, scene count, flag counts by type. Read this first.
- `scenes`: `[{i, t:[in,out], kf, vlm, ocr:[[text,score,box]], face:{n, box, blink:[l,r]}}]`; `vlm` only on flagged scenes (`--vlm-all`: all).
- `words`: `[[start,end,"word"]]`; `captions`: `[[first_seen,last_seen,"text"]]`; `black`, `freeze`, `silence`: `[[start,end]]`.
- `flags`: `[{t, type, detail, frame}]`, sorted by time. Read slices with `jq '{summary,flags}'` and `jq '.scenes'`, not the whole file.

**Flags** (each visual flag writes `keyframes/flag_<t>_<type>.jpg`)
- `black_flash`: black < 0.5 s that isn't at the start or end. `short_scene`: a scene < 0.25 s (flash cut).
- `static_hold`: freeze ≥ 3 s (the "no screenshot holds still > 3 s" rule). `dead_air`: silence ≥ 0.6 s inside the video.
- `text_cut_off`: an OCR box within 0.5% of a frame edge. `outside_margin`: an OCR box outside the 5% safe margin.
- `misspelling`: an OCR word (score ≥ 0.9, ≥ 3 letters, box ≥ 2% of frame height, so background text like a monitor behind me is skipped) that is not in the transcript, the `script.md` glossary or `/usr/share/dict/american-english`.
- `caption_desync`: a caption's first word seen > 0.4 s after, or > 0.6 s before, Whisper's start for it (resolution is the sample rate). `caption_not_spoken`: no transcript match within ±2 s. Band text counts as a caption only if it has ≥ 3 characters and ≥ 50% of its words are spoken within ±2 s.
- `eyes_closed`: both blink scores > 0.5 on a keyframe or on a scene's first/last frame (a cut on a blink).
- `face_edge`: face box within 1% of an edge. `face_lost`: no face where the neighbouring samples in the same scene had one. `text_over_face`: an OCR box overlapping the face box.
