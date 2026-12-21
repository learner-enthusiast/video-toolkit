# Subtitles

**Caption emphasis (English and romanized Hindi)**

- Script CAPS alone mark emphasis. The accent and pop are one effect, driven by the timeline word’s `hl`. Never choose extra words, type captions or set emphasis times manually. Keep normal spelling and case, including glossary terms and acronyms like RAG. Delivery marks `/` and `//` disappear from captions and SRTs. Keep literal slashes in terms like A/B.
- Generate the caption data with the tools below. Match the marked occurrence within its beat to actual aligned transcript words. Use its final `s` and `e` frames, including onset fixes. Ignore legacy `highlights` lists. Skip unmatched, estimated, hidden or warning-styled words and report them without stopping a render. Rebuild the Hindi timeline from its own cut transcript, MMS timings and `captions/hi-report.json` occurrence map.
- Use the shared `Captions` component with `words={timeline.words}` and `hideRanges={[[0, hookEndFrame(swapAt)]]}` for reels. No captions during the hook. Omit the hook range for long-form. Default to two words per page (`page_words` allows 1–3). When more than two marked words share a line, keep the two longest spoken durations, breaking ties in script order.
- At word onset, spring the heavy word to 1.2× in its brand accent, easing to normal by its end. Reserve each word’s box for the page, transform around its centre and reduce the scale on tight lines. Keep the whole line inside the platform safe zones. Brands can override `captionPop` (scale, color, style spring or ease) in their theme. Brand 4 red signals attention only.
- QA after timing fixes in each language, from `work/`: `vt-python tools/qa/caption_emphasis.py` (use `--long-form` for 16:9 or `--comp` for a different composition ID). Use the actual hook end in `config/hook.json`. Check one peak still per eligible word against the unscaled layout on that same frame. Read `qa/caption-emphasis.json` for skips and errors. Fix missing pops, stray marks, overlap, overflow or reflow. No full-video scan for this check.

**Tools** (run from `work/`; paths relative to the toolkit root)
- `vt-python tools/captions/build_timeline.py transcript/words_ctc_fixed.json <K> --config config/build_timeline.json`: script tokens on spoken times. `transcript/caption_text.md` has one `### B07` section per beat, in output order: start it with `tools/script_marks.py ../script.md --caption-text transcript/caption_text.md`, use tool-generated transcript corrections for variants. All episode settings (`fix`, `pins`, `time_fix`, `page_words`, `display`, `word_fix` with literal `~`) live in the config.
- `vt-python tools/captions/make_srt.py --out ../out/<name>_9x16.srt [--trailer-ranges audio/trailer_ranges.json --trailer-out ../out/<name>_trailer_9x16.srt]` (the bracket only with a trailer).

**Do**
- Generate the SRT from the final timeline's words (output times), never from the raw transcript.
- Write one SRT per edit: `out/<name>.srt`; with a trailer also `out/<name>_trailer_9x16.srt` (long-form: `_trailer_16x9.srt` too).
- Cues: at most 2 lines, about 42 characters per line, 1–6 s long. Break at punctuation or phrase boundaries, never between an article and its noun.
- Use my actual spoken words, but with correct spelling and casing for tech terms (e.g. pgvector, tRPC, PostgreSQL, GraphQL, Supabase, Turborepo). Keep a glossary in `script.md` and apply it to both the burned-in captions and the SRT.
- Series tag: captioned `<Series> #N` ("This is AI System Design #7."). Drop its comma in `caption_text.md`; in `work/config/build_timeline.json` set `"num": {"7": "seven"}` and `"display": [["design number seven", ["Design", "#7", ""]]]`.
- The closer is "Bye bye, sayonara!".
- Legacy (older recordings only): caption a recorded greeting as "Namoshkar!", spelled exactly like that (Whisper may write "Namaskar" or "Namaste").
- Where an edit replaced a misspoken word by agreement, the SRT shows the agreed word, the same as the burned-in caption.
- Leave no cues during the typing intro or the end card.

**Checks**
- Cue count is sensible. No overlaps, no negative durations.
- Spot-check three cues against the video at the start, middle and end. Each must land within 1 frame of the word.
- The SRT's last cue ends before the video ends.

**Gotchas**
- A trailer range that starts on a cue frame sits a fraction after the word: read the first words of every trailer SRT cue at each join.
- Unpunctuated Whisper stretches break cues: add the punctuation to the caption words and capitalise after `.?!`; never patch cues.
- Lower-case terms: `word_fix` capitalises, a `~` prefix in `display` stays literal.
- Captions show script tokens on spoken times (`tools/captions/build_timeline.py`): read its replace/drop report.
- Grep every SRT for `!!`, `..` and `,,`.
- Split an SRT cue on a pause only after punctuation or ≥ 24 characters: CTC words are short and leave fake gaps.
- Never split a cue after an article, possessive or preposition; close it at `.?!` once past 8 characters.
- `display` rules match a phrase with context ("U-P and Bihar"), never a bare short token.
