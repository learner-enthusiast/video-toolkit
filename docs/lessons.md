# Lessons (evidence behind the pipeline Gotchas)

**14-agent-memory inspect (2026-12-04):** the thorough inspect of a 167 s brand-4 reel timed out at 45 min, and the trailer at 30 min. PySceneDetect read dark-red noise as ~120 cuts (frame differences ~0.5/255), each captioned by a half-offloaded VLM. `--no-vlm` added.

No stage reads this file. Each pipeline doc keeps the one-line rule in its Gotchas; the story behind it (project, measurements, what happened) lives here, verbatim. Script paths in older stories are the per-project copies of that time; the tracked versions are in `tools/`.

## take-selection

- A retake cut that starts at Whisper's word end can swallow the next word (`sdai-12`: "wants Hindi, for" lost "Hindi"; Whisper put "Hindi" 0.3 s early). Before trusting the cut voice, diff its words against the script and decode each cut edge with a CTC window plus 20 ms energy.
- MFA word edges can sit inside speech (about 1 in 5 cuts on `sql-vs-nosql`). Snap every cut to measured silence: the first quiet 10 ms run (≥ 60 ms, below room tone + 10 dB) after the last kept word, and the last one before the next. Then check that the 20 ms at every edge is near room tone.
- Don't start the silence search before the word's end, or a stop-consonant closure inside the word (the "d" in "decide") reads as silence.
- A false start often runs straight into its retake with no silence ("…interviewer then the interviewer asked"). Search for silence on each side of the removed span separately; searching the whole gap finds the pause BEFORE the false start and keeps it in. Where there is no silence, cut on the MFA edge, then nudge to the 10 ms energy dip within ±100 ms and list those cuts for a listen (`bloom-filter`).
- MFA parks the first word in the leading silence; take Whisper's time for it. Don't "fix" other words from Whisper, because Whisper collapses repeats ("you say, you say").
- Render cuts with `trim=start_frame/end_frame` and `atrim=start_sample/end_sample` (1,600 samples per frame at 48 kHz). Time-based `trim` sometimes takes one boundary frame too many, and `concat` then pads the audio to match (+10 frames over 48 cuts).
- Teleprompter recordings: pauses carry room noise and breaths around −45 dB, so the "room tone + 10 dB" silence threshold finds no silence and keeps multi-second gaps. Raise the margin until the pauses go (20 dB on `kafka` and `redis-invalidation`, speech ≈ −12 dB), then check every cut edge's 20 ms is below −35 dB and nudge the rest to the quietest frame boundary within ±100 ms.
- MFA also parks short words ("then", "the", "one") on breaths inside long pauses, which keeps the pause as "speech". Look for words that start > 1 s from Whisper's time and sit at < −30 dB; pin them from the 50 ms energy envelope (`time_fix` in `config/build_timeline.json`) rather than trusting either aligner.
- Whisper can invent repeats ("cache cash logic"): settle every "repeat" with CTC before cutting it (`redis-invalidation`: one "cache").
- Don't align a whole recording as one MFA utterance. On `rate-limiter` (5:27, one utterance) MFA drifted 1–8 s around retakes and put a kept retake inside the cut take. Split the corpus into utterances at real pauses (energy gaps ≥ 0.5 s; place each word by its Whisper end − 0.1 s, since Whisper stretches starts back into silence; merge one-word chunks) and align a TextGrid. Then compare MFA to a CTC greedy decode over every chunk: median offset ≈ −0.07 s, and any word off by > 0.35 s marks a problem.
- All Whisper passes (plain, VAD, disfluency) can collapse a real restart ("once someone logs in, the… once someone logs in, limit…"; "user, key… user, key, or phone"). The CTC chunk scan (difflib against the corpus, look for inserted words) found both on `rate-limiter`; MFA drift in a stretch with no retake is the tell.
- One-take teleprompter reads (no retakes, `ag-ui`): skip MFA. An energy EDL is enough: 10 ms RMS, speech threshold −24 dB (±2 frame smoothing), compress gaps to 0.25 s, then snap each cut to the quietest 30 fps frame boundary inside its gap (plain rounding put 15 edges into speech). Don't merge short "breath" bursts between gaps: a −19 dB burst was the soft "th" of "they" and merging it clipped the word.
- Before cutting a "stumble" Whisper reports inside continuous speech, check the duration and energy: on `oidc`, "OpenID 2 bundle 2.0" was 0.9 s of unbroken speech (no dip below -17 dB), the natural length of "OpenID 2.0", and pass B heard just that. MFA squeezing the extra words into 0.03–0.07 s each is the tell. Don't cut it.
- Two-part recordings: one `build_edl` config per part (its own `start`/`end`, `cuts` and `out`); the tool exits on a cut outside the part's range. List `build_timeline` `time_fix` pins latest-first, or a moved word can make a later pin for the same word ambiguous.
- Re-transcribe the cut voice (plate `voice.wav`) and read it against `script.md` before composing. On `rag-pipeline`, all three source passes collapsed "evaluation, measure… measure retrieval" (3 s apart) into one "measure"; the energy EDL then cut "evaluation" and kept a stray "measure". Only the cut-voice pass showed it ("ask about measure measure retrieval").
- Rendering a cut's PICTURE with one `trim` branch per segment from a single 1080x1920 input buffers every branch's frames in RAM: 44 segments hit the kernel OOM killer at 16 GB (`jwt-explained`, exit 137). Audio `atrim` branches are fine. For picture use one `select='between(n,f0,f1-1)+…',setpts=N/(30*TB)` stream (frame-exact, no buffering).
- Look at frame 0 of the cut: on `jwt-is-dead` it landed mid-blink, 0.1 s before the first word. Start the first segment on an open-eyes frame a few frames earlier (`first_in` in the EDL config), then shift the word times by the added frames / speed.
- Breaths between sentences can sit at about −30 dB and pass a −32 dB speech threshold as a 0.6–0.8 s "speech" run, which leaves ~1.2 s of dead air after the cut (`system-design-of-ai/01-streaming`: after "same flow" and "as it thinks"). The cut-voice Whisper pass shows them as a word lasting > 1 s. Map that output time back through the EDL, check the source energy (a flat −30 dB plateau with no −13 dB peaks is a breath), and add an explicit cut for it.
- A beat pause the brief asks for ("half-beat before 'But'") may have no source silence to stretch: on `system-design-of-ai/03`, "search.But" was spoken with a 40 ms gap and the 1.1 s pause came after "But", and Whisper put "But" on the next word ("being"), so a `long_before` hold landed between "But" and "being". Find the word from the energy runs, not Whisper; then split at the dip and splice in a slice of real pause from the same take (`hold_inserts: [[split_t, sil_a, sil_b]]` in the `build_edl` config). Cover the two jump cuts with the HEAD punch-in.
- Phone recordings in the home room (`system-design-of-ai/08-long-running-requests`): breaths between beats sat at −29…−34 dB for 0.4–0.6 s, so a −32 dB speech threshold kept five 1.1–1.4 s gaps (the cut-voice Whisper showed "but", "so" lasting > 1 s). Raising `thresh_db` to −29 removed them (163.9 s → 158.2 s) with every edge still ≤ −35 dB after `nudge_edges.py`. Check the cut-voice Whisper for words > 0.9 s before accepting a cut.
- Snapping sentence starts to measured onsets (`build_cfg.py`): use the same speech threshold as the EDL (−29 dB on the phone setup), and search up to +0.9 s after Whisper's start. Whisper puts sentence starts on the breath before them (up to 0.4 s early: "Last" at 35.22 s, speech at 35.6 s), so a ±0.4 s window found no onset for 26 of 63 starts on `system-design-of-ai/10-batch-inference` and those gaps fell back to the 0.15 s within-sentence pause.
- CTC parks the first and last words early ("Namoshkar!" 0.07 s long, "sayonara" 0.36 s before its energy). Pin them from the 10 ms energy envelope (`pins` in `config/build_timeline.json`) before anchoring the opener hold or the end card on them (`system-design-of-ai/10-batch-inference`).
- `build_edl`: `end` stays at `last_out` (sayonara end + ~1.25 s; the default when `end` is omitted), never the source length. On `system-design-of-ai/11-max-tokens-and-truncation` a sound after the wave (246.97 s) became a speech run past `last_out` (245.3 s); `last_out` then set that segment's end before its start, and the voice came out 1.66 s longer than the EDL with the recording's tail appended. After every EDL build, assert no segment has `end <= start` and that `sum(frames)` equals the rendered voice length.
- Whisper can merge a retake of a short line into one sentence: "Your stopped mid-sentence… Your AI stopped mid-sentence" came back as one "Your AI stopped mid-sentence" spanning both takes (`11-max-tokens-and-truncation`, 16.7–19.1 s). Run the windowed CTC source decode (`ctc_windows.py`, 8 s / 7 s hop) before choosing takes; it heard both attempts.
- Whisper word times can drift seconds off on a long teleprompter read (`system-design-of-ai/09-prompt-caching`: "So remember" 245.1 vs real 250.9 s, "Namoshkar" 5.54 vs 3.44 s), which put a 0.5 s hold on a breath. Snap sentence starts from the windowed CTC source decode (`ctc_src.txt`, onset = last energy start within −0.45/+0.06 s of the CTC time) instead.
- Hook-first reorder of a first-recorded "Namoshkar!": `insert_after: [[hook_end, a, b]]` in the `build_edl.py` config moves the source range to right after the hook segment (`09-prompt-caching`).

## transcribe

- Whisper confidently "fixes" misspoken words to the script. When the aligner and the audio disagree with Whisper, trust the audio.
- Keep logs in `work/logs/`; the console output is huge.
- The VAD pass can drop a whole sentence (on `redis-interview` it dropped a 3 s interviewer question) and merge two takes across a part join. Re-transcribe those windows on their own; their word times are better than either full pass.
- whisper-ctranslate2 can die with "CUDA failed with error out of memory" late in a file while still printing "Transcription results written" and leaving the output folder empty. Check the JSON exists and grep the log for "out of memory". On `bloom-filter` the prompt-conditioned pass A died at 2:52 twice on an otherwise idle 4 GB card (also at `int8`); `--condition_on_previous_text False` fixed it.
- The VAD pass (B) can also invent sentences in pauses ("In the end, it was a total failure.", `rate-limiter`). Treat any B-only line as a hallucination until CTC confirms it.
- Whisper word STARTS on the final (cut, sped-up) voice run early: median +0.20 s (p90 +0.38 s) on `scion`, because it stretches each start back into the preceding pause. Captions and every word-triggered visual landed early. Fix before building the timeline: CTC greedy-decode the whole voice (wav2vec2, 20 s windows), match words with difflib, take the CTC onset − 0.03 s, interpolate the offset for unmatched words (`scion` `work/scripts/align_ctc.py`, 70% matched). Spot-check 3 words against a CTC window decode afterwards.
- wav2vec2 CTC (`wav2vec2-large-960h-lv60-self`) in fp16 returns ALL blanks for windows over ~10 s (no error, 0 words; `jwt-explained`). Run it in fp32 with 8 s windows + 1 s overlap (~1.5 GB, fits beside another job), and reject CTC−Whisper offsets outside −0.3…+0.8 s as difflib mismatches (interpolate those instead).
- The cut-voice Whisper pass can ALSO collapse a retake: on `docker-is-dead` it read "He says Docker is dead, and in 2022, Kubernetes… He says Docker is dead and in 2022 Kubernetes really did stop using it" as one sentence, so 3.5 s of a false start survived into the voice. Before building captions, run a windowed CTC decode of the whole cut voice (8 s windows, 7 s hop) and diff it against `script.md` (`docker-is-dead` `work/scripts/ctc_scan.py`): any REPLACE/INSERT block that is longer on the CTC side than the script and isn't a number/acronym spelling ("o c i", "two fifty six") is a hidden repeat. Fix the EDL, then re-run the voice chain.
- Whisper can hide a whole retake inside one stretched word: on `jwt-is-dead` "assertions." ran 2.4 s and swallowed a 3.3 s retake of the same line, leaving 2.5 s of apparent dead air after the cut. After building the timeline, list every word longer than 1 s and CTC-decode its window before trusting it.
- CTC onsets more than +0.45 s after Whisper's start are usually difflib mismatches (`jwt-is-dead`: "default." landed on Whisper's END of the word, so captions ran 0.6–0.8 s late near the end). Don't take Whisper + offset blindly either: sentence starts after a pause are where Whisper stretches back. Take the energy onset between the two times (first rise above −28 dB after ≥ 60 ms below −35 dB), else Whisper + the median offset (`jwt-is-dead` `work/scripts/clamp_ctc.py`).
- CTC onsets (`align_ctc.py`, onset − 0.03 s) still ran a median 0.115 s LATE (p90 0.31 s) against the real speech onset on `docker-is-dead` (1.30x voice), measured on the 103 words that follow a pause. video-inspect's `caption_desync` flags are dominated by its own Whisper running early, so don't trust those numbers; measure against the energy envelope instead. Fix: `work/scripts/retime_onsets.py` snaps each pause-led word to its quiet→loud onset (≥ 50 ms below −35 dB, then > −28 dB, searched in [s − 0.4, s + 0.15] s) minus 0.03 s and interpolates the correction for the words in between (median after: −0.03 s). Run it on `timeline.json` before the first render; every `at()` trigger moves with it.
- Sentence-first words stayed 0.5–1.26 s EARLY after `align_ctc.py` + `clamp_ctc.py` + `retime_onsets.py` on `vectorless-rag` (1.00x voice, one-take read): difflib dropped them from the CTC match, the interpolated offset was too small, and `retime_onsets` clamps at +0.40 s. "But there's a catch" would have cut to the dark punch 1.1 s before I said it. Fix (`vectorless-rag` `work/scripts/build_timeline.py`, "ctc refine" block): match the SCRIPT tokens against the literal windowed CTC decode (`ctc_windows.py` → `ctc_full.txt`, already made for the repeat scan), take the energy onset − 0.02 s only when the word leads after a pause (onset later than the previous CTC word), else CTC time − 0.06 s; drop corrections outside −0.35…+1.4 s as mismatches and interpolate the rest. Then list every word whose start differs from its CTC time by > 0.3 s: it should be a handful of number/acronym tokens, never a beat's first word. Again on Sentence-first words still landed 0.3–0.9 s EARLY on the previous word's tail after `align_ctc` + `clamp_ctc` + `retime_onsets` on `system-design-of-ai/04-cost-metering` (13 words, every beat switch among them: "But behind" at 43.17 s instead of 44.05 s). Fix: `work/scripts/fix_starts.py` on `timeline.json` after the retime (in `compose_data.sh`). It moves a word only when the previous script token ends in `.,:?!`, a ≥ 0.15 s quiet run (< −36 dB) begins within 0.45 s of its start, the NEXT word also starts after that run ("Read it." stays), and speech resumes within 1.2 s; new start = onset − 0.03 s. Test punctuation on the raw script token and skip hidden display tokens, or a merged "25¢" (hidden "cents.") jumps onto the next sentence.
- `retime_onsets.py` looked back 0.4 s for a quiet→loud onset from every word. On a 1.30x voice (`system-design-of-ai/02-token-rate-limiting`) that reached past the previous word, so mid-sentence words snapped to the sentence's first onset: 98 caption words collapsed onto their neighbour's frame ("A hundred requests" all at 0.02 s). Never search before the previous word's start + 0.08 s (fixed in that project's `work/scripts/retime_onsets.py`: 13 near-collisions left, all short function words). After the retime, count words that start < 2 frames after the previous one.
- Word times in `timeline.json` are fractional frames after the retime. Round inside `at()` and round any frame passed to `renderStill` ("Argument for frame must be an integer").
- Whisper silently drops short code-mixed Hindi phrases on the cut voice ("Now kab khulega and when do you open" came back as "now and when do you open" on `sdai-03-semantic-caching`) and stretches the neighbouring word over the gap ("now" spanned 0.9 s). The script-token timeline then squeezes the missing words into ~0.1 s. Check every `MISSING`/`FILLED` line from `build_timeline.py`, decode that window with `ctc_window.py` ("NOW CUP CULEVA AND WHEN DO YOU OPEN") plus 50 ms energy runs, and pin the phrase's word times (`PINS` in that episode's `build_timeline.py`).

## subtitles

- Whisper with `--condition_on_previous_text False` can return a long stretch with no punctuation or capitals (`ag-ui`, 0:26–1:35). Captions then page badly and the SRT splits mid-sentence. Add the punctuation to the caption words (a phrase → mark list in the caption text, then capitalise after `.?!`) instead of patching cues; capitalising every cue made it worse.
- Glossary terms that must stay lower-case (`docker build`) get capitalised by `word_fix` ("docker" → "Docker"): mark them literal in `display` with a `~` prefix (stripped at output). Highlight words that recur light up everywhere unless scoped: put the target in brackets inside a phrase (`'an [image] is'`).
- Script-driven captions (`docker-is-dead`; now `tools/captions/build_timeline.py`): difflib-align the script tokens to the CTC-timed spoken words; equal/replace blocks take the spoken times and show the script token (spelling, casing, punctuation and agreed misspeak fixes come free), script-only words are interpolated, spoken-only words are dropped unless whitelisted (real extras like "the real reason"). Replaced ~60 hand-written FIX/PUNCT/CAP rules and also dropped Whisper's invented repeats. Print the replace/drop report and read it.
- A caption token that keeps its own `!` ("Namoshkar!", "sayonara!") plus the stored punctuation field printed "Namoshkar!!" in the SRT (`system-design-of-ai/05`). Strip the token's trailing `!` before appending the punctuation, and grep every SRT for `!!`, `..` and `,,`. Also split a cue after a comma once it passes ~40 characters: an 84-char cap left 45–52-char lines and a line ending on "the".
- CTC-aligned words can be only ~2 frames long, so a "gap > 18 frames → new cue" rule splits mid-phrase ("Both / cost 25¢", "Next / in AI System Design", `04-cost-metering`). Split on a gap only when the previous word ends in punctuation or the cue already has ≥ 24 characters (`make_srt.py`).
- The `≥ 24 characters` gap split still broke "…rediscovering code your / team already wrote." (a 0.6 s pause after "your"), and a sentence shorter than the 20-character flush ("team already wrote.") then ran into the next sentence in one cue (`Graphify`). Never split on a gap right after an article, possessive or preposition (a, an, the, your, to, of, in, with, and), and close a cue at `.?!` once it has > 8 characters.
- Caption display rules (`DISP`) for short tokens must carry context: a rule `U-P → UP` also turned "adds up to 35%" into "adds UP to" (`sdai-12`). Match the phrase ("U-P and Bihar"), never the bare token.

## qa

- Re-transcribing the delivered (sped-up) video with Whisper to check script coverage: it hallucinates ("Bye. Bye. …" over the end card, "free" for "cheap to write", "REST" for "while the frontend waits" on `graphql-vs-rest`). Settle every missing line with a CTC decode of the final audio (`tools/captions/ctc_window.py`) before calling it missing.
- Sped-up edits (`setpts=PTS/k` + `atempo=k`, output `-r 30`): ffmpeg's CFR output duplicated the first 2 frames, so the picture ran a constant ~60 ms behind the voice (`redis-interview`). Audio checks against the voice track don't catch it. Also compare plate frames against the source frames the EDL + speed map them to (`work/scripts/qa_sync.py` in that project): the best match must be offset 0. Fix: drop the extra leading frames (`trim=start_frame=N,setpts=PTS-STARTPTS`) so the frame count equals round(cut frames / k). Better: put an `fps=30` filter right after `setpts` (`setpts=PTS/k,fps=30`); it gives exactly round(cut frames / k) frames at offset 0 with no trim (`bloom-filter`, 1.10x: 5,830 → 5,300). Don't combine it with the trim, or the picture runs early.
- Lip-sync by jawOpen-vs-audio-envelope correlation is useless for a teleprompter talker: corr 0.04–0.27 with lags −8…+5 frames even on the raw source (`scion`). Measure picture sync instead with motion energy: the output face panel's mean abs frame diff vs the source frames the EDL + speed map to, inside 4–11 s uncut segments, lag search ±8 (`scion` `work/scripts/qa_sync2.py`, corr 0.63–0.87).
- Remotion `OffthreadVideo` with `trimBefore` + `playbackRate` 1.23 showed the picture a constant 1–2 output frames LATE vs the voice (no drift) on `scion`. An advance of 2 source frames over-corrected (median lag −1.5 → +1.5 over 8 segments); 1 source frame centres it. One segment's lag is noisy (±1.5 frames): always take the median over ≥ 8 segments with corr > 0.5 before and after a fix.
- `SYNC_SRC_FRAMES` in `Presenter.tsx` is per plate, not a constant to copy: scion's +1 made `docker-explained`'s picture ~0.7 frames early on average (lags −1…+2). Measure both sides before changing it: `qa_sync2.py` (picture) and `qa_audio_lag.py` (voice envelope vs the source segment, time-scaled: +10 ms on every segment there, so the voice was exact and only the picture offset needed fixing). Same lesson: The "advance 1 source frame" fix from `scion` over-corrected on `jwt-explained` (Remotion 4.0.541, `playbackRate` 1.05): the motion-energy check measured the picture +1 source frame EARLY in 5 of 6 HEAD windows (corr 0.75–0.89). Without the advance it measured −1 (picture late) in 5 of 6 windows, so the true offset is ~½ frame either way: both pass 0 ±1. Measure first; don't chase a half-frame with re-renders. Only correlate FULL-mode windows on a reel: in SPLIT the face is a scaled square crop, and a fixed crop compares the graphic card against the face (corr ≈ 0.1, meaningless).
- The 5 s beat sheet (`fps=1/5,…tile`) samples ~2.5 s AFTER the burned-in timestamp (the `fps` filter rounds to the nearest tick), so a tile stamped 0:10 is the frame at 0:12.5. Read the caption in the tile to place it before calling a scene late or empty (`vectorless-rag`).
- Sheets of the delivered file caught three "base layout arrives late" scenes that the per-scene stills (taken near each scene's end) could not: a title card empty for 0.5 s, bars with nothing on screen for 6 s, a stopwatch row missing for 3.6 s. Also render one still ~12 frames after every scene START.
- The restate test catches "wrong vs right" beats that only read through narration: on `system-design-of-ai/06-cancellation` the fresh agent said the fix is to "listen for req close" (the WRONG one), because the 5 s sample landed while only the struck-through grey `req.on("close")` card was on screen and the right card came 5 s later. Grey + strikethrough was too quiet; a `Stamp` "wrong" on the bad card when the word is said fixed it. Mark a wrong option loudly the moment it's called wrong.
- Fixed-height blocks clip what is inside them: a compact `PromptStack` row (84 px) cut the tool chips' underscores in every request card on `system-design-of-ai/09-prompt-caching`, and the stills QA missed it because the cut chips still read as plain text. Zoom into chip and code rows at full size in the vision pass.
- Never copy a tool into a project. Re-take the episode's HEAD/emphasis spans from its `plan.ts` into `config/qa_sync.json`; a stale phrase fails by name.

## composition

- Code in a 9:16 grid card (972 px wide) needs ≥ 28 px JetBrains Mono to read on a phone; 23–26 px looked fine in the editor and was unreadable at half scale. Wrap long lines and drop trailing comments instead of shrinking the font (`graphql-vs-rest` resolvers card).
- A still `N` frames after a trigger word can land in the next scene; pick still frames inside the scene's own window (between its trigger and the next scene's).
- Draw scenes once in a fixed logical card (972x900) and scale it into the card: in long-form, one scene file serves its 16:9 main and 9:16 trailer. A reel only ever scales into the 9:16 card.
- A dark question card with a kicker ("Today's interview question:") must start TYPING after the words the kicker already shows, but the kicker itself lands on the first spoken word. Typing from the first word duplicated the kicker; delaying both left the card empty for 1.4 s (`rate-limiter`: `kickerAt` prop on Question).
- `at()` throws only at render time, so `tsc` passing proves nothing about phrases. Render one still per scene (a bundle-once still script, half scale) right after writing the scenes; it catches missing phrases and layout collisions in one pass.
- "HEAD, dark style" punch on a portrait talking head (`ag-ui`): keep me full frame, dimmed (`brightness(0.38) saturate(0.6)` via the layout blend), and put the punch graphic on the wall above my head (y ≈ 96–500). Hiding me (bloom-filter's DARK) loses the HEAD beat the brief asked for.
- Whisper on the cut voice parks short words ("a" before "spinner") in the preceding pause, up to 1 s early; video-inspect's `caption_desync` catches it. Pin it from the energy envelope (`pins` in `config/build_timeline.json`), and recheck any trailer segment that starts there.
- A wordmark logo inside a small UI element (a sign-in button, a 56 px lane header) shrinks to unreadable; use the company's official mark there (Google's four-colour "G", saved as `google-g.svg`) and keep the wordmark for logo walls (`oidc`). Likewise, A wide wordmark (MCP 1338×195) in a square logo slot shrinks to a hairline. Give wide logos a wide box (`logoW`), never a square.
- An SVG whose `width`/`height` don't match its `viewBox` aspect (`oidc` `openid.svg`: 320×120 around a portrait viewBox) renders at its declared box. Size the tile to the declared aspect; editing the attributes clipped the wordmark to "Op".
- Lane headers that start larger for an intro beat overlap once three share a 972 px card; move them (spring the y) but keep their size (`SequenceFlow`).
- Hyphenated and possessive words are one token in the word data ("platform-issued", "company's", MFA-merged "a one-time"), so `at("or a platform")` or `at("lets the company")` throws at render time. Write the token as spoken (`at("a-one-time")`, `at("lets the company's")`) and run a phrase check over every `at("…")` against `timeline.json` before any still render (`tools/captions/check_phrases.py`, run from `work/remotion/`): one crash costs a whole bundle + render pass.
- Rows scrolling out of a clipped list leave half-chips under the header; fade the list's top edge with a CSS mask (`linear-gradient(to bottom, transparent 0, black 56px)`).
- Spreading `style={{ opacity: undefined }}` into a component whose own `style` sets opacity from its spring wipes the entrance (React drops the key). Wrap the component in a div for extra opacity or filter instead.
- An unscoped `at("its client id")` resolves to the FIRST time I say it: in `oidc` Part 2 that was the login step 2 line, 1 min early, so a later scene showed a row before I spoke it. Scope repeated phrases to their beat (`at(phrase, from)`); the phrase check lists every unscoped phrase spoken more than once.
- Remotion composition ids allow only a-z, A-Z, 0-9 and `-`: `Short_p1` throws at bundle time (validateCompositionId), and every still/render in that batch dies with it. Use `Short-p1`.
- Word data stores number words as digits ("one" → `1`, "five" → `5`, "fifty" → `50`), so `at("best one first")` and `at("two indexes")` throw. Apply the same number map inside `at()` and the phrase check, and in the highlight-phrase matcher, or highlight words like "top five" silently never light up (`rag-pipeline`). Also: The phrase lookup's number map turns "Three" into "3", so `at('Three')` matched "under 3 minutes" in the hook and idea 3's card rendered over every scene from 0:09 on (`scion`). Anchor numbered list items with the next word (`at('Three source')`) or a `from` frame.
- Running canvas (`components/specs/PipelineCanvas.md`): stations have transparent backgrounds, so connectors drawn centre-to-centre cut through titles and gauges. Draw them edge-to-edge inside the gaps.
- An element whose `style` sets a positioning `transform` (`translate(-50%,-50%)`, a flip) and then spreads `enter()`/`popIn()` loses the positioning: the entrance transform overwrites it, and the "Works offline" badge slid half off-frame (`scion`). Put the positioning transform on an outer div and the entrance on an inner one.
- Check the contact sheets for scenes whose first visual waits for a later word: a SPLIT card sat nearly empty for 1–2 s at the start of 4 scenes (`scion`). Bring the scene's base layout in on the scene's first word; trigger only the details on later words.
- A 10-frame overlap between card scenes (old one fading while the new one springs in) ghosts a busy card under the next one on the beat sheet (`jwt-is-dead`: PublicVerify under TypedKeyGate). Use a 2-frame overlap.
- An end-card links panel "over my chest" at y 1250 covered my chin and the mic on `vectorless-rag` (I sat lower in frame than on `bloom-filter`). Place it from the face track: top edge ≥ face centre y + 0.75 × face width (y 1340 here), and check the last frame's still.
- A sentence that starts a dark HEAD/FULL punch needs its first word's time verified against CTC before the first render (see `pipeline/transcribe.md`, sentence-first words): state switches trigger on those words more than on any others.
- Stamps have an opaque panel: a 78 px BLOCKED stamp hid the whole sedan it was stamping. Size the stamp to ≤ 60% of the object's width and land it on the lower half so the object still reads.
- Step badges (①②③) on a full-width code card: anchor them on a SHORT line of each step (`res.flushHeaders();`, `stream: true,`, the `for await` line) and light the long line with a highlight instead. A badge at the right edge of a 52+ char line at 28 px covered its last characters (`sdai-01-streaming` SSE card).
- Something that "drops" from one panel into another (tokens falling from a server box onto a phone) must be rendered AFTER the target panel in the JSX: an opaque panel drawn later hid the falling chips completely (`sdai-01-streaming` two-lanes scene).
- A script can give a code card its own `[mm:ss | SPLIT]` cue with no spoken words under it (the lines are said during the diagram before it). After the cut there is no time for that card. Put the code under the diagram in the same FULL card and light each line on the word that names it, or the card flashes by unsynced (`system-design-of-ai/02-token-rate-limiting`: rate-limiter flow + `redis.incr` card, budget bar + hold/settle card).
- A to-scale bar can make the point invisible: a 2,200-token hold on a 50,000 budget is a 4% sliver. Show a labelled zoom ("the last 5,000 tokens") instead of faking the proportions. Check the script's on-screen arithmetic too (that script's "unused 900" was 300).
- A dark FULL scene whose first element waits for a number said 1.5 s in ("…costs around twenty rupees") is an empty black card until then; in a trailer segment that starts there it is the opening frame. Bring the counter in at ₹0 on the scene's first frame.
- The end card runs past the last EDL segment, and `SegVideos` kept playing the source there: on `system-design-of-ai/06-cancellation` the 4 s card showed me reaching for the phone (source after the out-point). Hold the out-point frame instead (`<Freeze frame={0}>` around an `OffthreadVideo` that starts at `last.srcOut − 1`, that project's `lib/layout.tsx`) and dim it with a dark layout key under the card.
- JetBrains Mono ligatures turn `=>` into ⇒ and `??`/`!=` into glyphs, so on-screen code no longer matches the script character for character. Set `fontVariantLigatures: 'none'` on every code/terminal span (done in the shared `CodeCard`).
- Bundle scripts (`renderStill` via `@remotion/bundler`) don't read `remotion.config.ts`: with the shared `src/shared` symlink they fail with "Can't resolve '@remotion/google-fonts/Inter' in components/code". Pass `webpackOverride: (c) => ({...c, resolve: {...c.resolve, symlinks: false}})` to `bundle()` too.
- A dark HEAD punch keyed a few frames before the face cut dims the end of the previous shot. Key it on the segment boundary (`TL.segments[i].from`) when the punch starts on a cut.
- FULL-card footers (`FootCap`) are one nowrap line in a ~900 px box: Inter Black runs ~0.6 em per character, so keep a footer ≤ 40 characters at 34 px (≤ 30 at 44 px). Three footers clipped at 42–44 px on `system-design-of-ai/10-batch-inference`; the contact sheet caught them, the 0.5x stills did not (they were sampled before the footers appeared). Sample one still after each footer's trigger word.

## video-inspect

- Never name the script `inspect.py`: it shadows the stdlib `inspect`, and numpy's import then fails as a circular import of scenedetect.
- Phone footage stores 1920x1080 with a 90° rotation flag, and ffmpeg auto-rotates on decode. Read `stream_side_data=rotation` (or the `rotate` tag) and swap W/H, or the summary says landscape while every frame is portrait (IntroVideo `main.mp4`).
- moondream (100% GPU, 1.2 GB) captioned me as "urn of flowers on a desk…" on IntroVideo; qwen2.5vl:3b got "A man in a blue hoodie… talking". Use qwen. On the 4 GB GTX 1650 it runs ~57% on the GPU whatever `num_ctx` is (the weights don't fit): ~25 s to load, then fast per frame. That's a hardware limit, stated in the report's notes, not a silent fallback. Use `qwen2.5vl:7b` on ≥ 8 GB.
- An Ollama model still loaded from earlier (keep-alive) holds ~2 GB: Whisper then dies with "CUDA failed with error out of memory". The script unloads Ollama first.
- `ollama run <model> "prompt"` from a non-TTY shell with open stdin waits forever. Use the HTTP API, or `< /dev/null`.
- `pip check` reports "scenedetect requires opencv-python". That's expected: it was installed `--no-deps` and uses the headless OpenCV.
- The first PaddleOCR run downloads PP-OCRv5 mobile into `~/.paddlex/official_models` (~30 s). After that it does ~0.1 s per frame in ~0.4 GB VRAM.
- B-roll / vlog footage (no talking head) also needs a quality pass, which the table above doesn't cover: at 5 fps on 480 px greyscale, Laplacian variance (sharpness), mean luma (dark < 40, blown > 215), `cv2.phaseCorrelate` shift between frames minus its 1 s moving average (camera shake, % of width), and mean abs frame diff (content motion). Report it per scene and per second; it's what ranks shots. No tracked implementation exists yet.
- On an edited cut, every hard cut reads as a huge phase-correlation jump, so `shaky` fired on 9 cuts of `fannout-day-01`'s rough cut. Zero the jitter within 0.4 s of each scene boundary.
- `freezedetect` prints no `freeze_end` when the freeze runs to the end of the file (an end card, a slate). Close it at the video's duration, or the report shows a nonsense length.
- Phone desk footage can show private screens (Gmail inbox, Google account recovery on `fannout-day-01`). Look at the monitors on the contact sheet before you plan any punch-in on a screen, and blur them when you're unsure.
- No flag catches a scene that was never built. On `redis-invalidation` Part 1, the storyboard beat D8 (Facebook memcache leases) had no component, so the SPLIT grid card sat empty for ~6 s and inspect raised nothing. Before the final render, check every storyboard row against a component, and on the contact sheet look for blank cards in SPLIT.
- `text_over_face` with tiny OCR strings like `ATX3`, `AYAD`, `AT23` is the red wall sticker behind me (and the signature at the end), not overlay text. Treat it as a false positive.
- `caption_desync` pairs a caption's first word with the nearest same word within 2 s, so a short word ("a", "the") can match an earlier occurrence and report +1.7 s (`jwt-explained` "a JWKS"). Check the timeline word time before acting. `misspelling` fires on intentional strings (a JWT token, `wordlist.txt`): treat code/token text as false positives.
- PySceneDetect finds very few scenes on a reel whose cuts are spring morphs (9 scenes in 2:51), so keyframes alone miss most beats: always look at the 48-tile contact sheet as well.
- Once captions are CTC-aligned (`pipeline/transcribe.md`), `caption_desync` at +0.5…+0.7 s is Whisper's early-start bias, not a late caption: on `jwt-explained` (thorough, 6 fps band) all 19 flags had the caption within 1–3 frames of the CTC onset. Check flagged words against the CTC word times before changing anything; consider comparing to CTC-corrected starts in the script itself. Same on `sdai-03` (51 flags, +0.6…+1.4 s): frame grabs at the timeline word start showed the karaoke word already lit; the +1 s+ ones were footer chips under the card ("LLM call ×4", "Same meaning → close together") read as captions. A fast check: grab the caption band at the timeline start of 2–3 flagged words and look. Again: `caption_desync` reported a median +0.7 s on `system-design-of-ai/08-long-running-requests` (44 flags) while the captions actually led speech by 0.03 s at every clean energy onset (20 ms envelope of `audio/voice.wav`). Check a handful of flagged starts against the envelope before touching the timeline; the flag also fires on FULL-card footers (FootCap text), which aren't captions.
- Back-to-back inspect runs in one shell loop can OOM at the next run's Whisper load while the previous process is still freeing VRAM. Wait for an empty `--query-compute-apps` between runs.
- `--thorough` grabs 1 s keyframes up to the end; a frame at t = duration (153.00 s of a 153.033 s file) comes back empty and crashed face detection (`cv2.cvtColor … !_src.empty()`) on `system-design-of-ai/10-batch-inference`. The keyframe loop stops at `DUR − 0.1` (kept in `tools/inspect/video_inspect.py`).

## render

- Stop a render by PID (`pgrep -f 'remotion render'`, then `kill <pid>`), never `pkill -f <script name>` from the same shell: the pattern also matches your own command line and kills it (`sdai-12`).
- Check the voice WAV's start offset against the timeline. A mis-laid voice track once started 2.5–4 s late, and only the A/V check in `qa.md` caught it.
- Keep masters until I approve the finals, so re-encoding never means re-rendering.
- A looped still input (`-loop 1 -i mask.png`) never ends, so `-shortest` alone doesn't stop a `-filter_complex` encode: one ran for 1 h and wrote 1.4 GB. Add `shortest=1` to every framesync filter (`overlay`, `alphamerge`) and `-frames:v <source frames>` as a hard cap.
- Never edit a stage script while a runner is executing it: bash reads the file as it goes, so the running job picked up half an edit ("JOBS: unbound variable") and skipped every encode (`kafka`). Edit a copy, or wait for the job to finish.
- Project folders may be renamed mid-project with shell-special characters (`oidc` → `oidc-6&7.11.26`). Stage scripts must not hardcode the project path: derive it (`W="$(cd "$(dirname "$0")/.." && pwd)"`) and quote every path, or an unquoted `&` backgrounds half the command. Tell the Haiku runner to `cd` with the quoted path.
- A 1080x1920 portrait source with ~44 `OffthreadVideo` segments grew the Remotion compositor to 8.8 GB and the kernel OOM-killed it at frame 1,350 (`jwt-explained`, while another session's render held 5.6 GB). Pass `--offthreadvideo-cache-size-in-bytes=2000000000` and `--concurrency=3`, and check `free -h` for other projects' renders before starting. Stopping a chain: kill by PID; `pkill -f <project path>` also matches (and kills) your own shell.
- A background render chain can outlive the shell that launched it: on `docker-explained` the notifying shell died (exit 144) while `render_all.sh` kept going, and a manual re-run of its delivery step wrote the same MP4s at the same time. Both "finished" with exit 0 and a valid-looking ebur128, but the files had corrupt H.264 NAL units and an undecodable AAC track (−70 LUFS on re-read). Before re-running any step by hand, `pgrep -f <chain script>`; run chains only through `tools/jobs/batch.sh` (one batch per project) and wait for it to end; verify every delivery with `ffmpeg -v error -i out.mp4 -f null -` (no output = clean).
- Remotion's default 28 s `delayRender` timeout can expire while `OffthreadVideo` seeks a 1.2 GB 1080x1920 NVENC working copy, killing the whole render at frame 0 (`jwt-is-dead`: both trailers, which nest Main several times, and one still batch). Pass `--timeout=120000` to `remotion render` and `timeoutInMilliseconds: 120000` to `renderStill`.

## gpu

- On a 4 GB card (GTX 1650), Whisper large-v3 does not fit in float16. Use `compute_type int8_float16`.
- MediaPipe's Python face detector runs on the CPU only. That is expected; report it rather than hiding it.
- Run one heavy GPU job at a time on small cards. While one runs, small side jobs (stills, thumbnails, rembg, contact sheets) go on the CPU instead of waiting: Remotion without `gpu-run` and with `--gl=swangle`. Log that they ran on the CPU (CLAUDE.md exception).
- If a check fails, find the cause (driver, PATH, missing libs). If it truly cannot be fixed, stop and tell me.
- The card may be shared with another Claude session (another project transcribing at the same time). An OOM in Whisper usually means someone else holds VRAM: check `nvidia-smi --query-compute-apps=pid,used_memory` and `readlink /proc/<pid>/cwd`. Never kill another project's job; wait for it, or transcribe short windows (a few seconds each fit beside it). Two sessions sharing the card take turns badly: another project's back-to-back Whisper passes OOM'd our final-voice Whisper and CTC three times (`docker-explained`). Wrap every GPU step in a wait-and-retry helper: block until `nvidia-smi --query-compute-apps=process_name` lists no `python`, run, and retry on "out of memory" (`tools/jobs/gpu_wait.sh`). A second session's Remotion render can also start beside yours; it only slows both, so leave it.
- Whisper large-v3 at `int8` peaked at ~3.3 GB on the GTX 1650 on one video, but see the next point: it is not always the safer choice.
- `whisper-ctranslate2` exits 0 on "CUDA failed with error out of memory". Judge a pass by its output JSON existing, not the exit code. Wait for an empty `--query-compute-apps` before each pass (another project may run passes back to back) and retry a pass that left no JSON.
- Whisper OOM at the same spot on every try, alone on a free card, is the temperature fallback: it samples `best_of` (default 5) candidates at once. On `graphql-vs-rest` both `int8` and `int8_float16` died ~1 min in; `--best_of 1` finished at 2.2 GB. Pass `--best_of 1` by default on a 4 GB card.
- A wait loop like `while pgrep -f whisper-ctranslate2` matches its own shell's command line and never ends. Match the interpreter path instead (`pgrep -f '^/home/…/venv/bin/python3'`).
- `int8_float16` can OOM even on a 40 s clip at ~2.6 GB with a free card (`jwt-explained`, GTX 1650, large-v3, beam 5): the error lands right after "Detected language". `--compute_type int8` (beam 5) and `int8_float16 --beam_size 2` both finished. Test a 40 s window first when a pass leaves no JSON.

## thumbnail

- Measure the headline against the cutout's head box, not just the safe margin. On `redis-invalidation`, 4 of 6 variants ran their second line ("Cache didn't", "can kill your", "at midnight?") under my head, and only the short two-word headlines stayed clear. Keep each line ≤ ~12 characters at 96 px, or wrap it to three lines.
- rembg `u2net_human_seg` kept a chunk of the chair back and a pink hair fringe on `docker-explained`'s `thumbnail_raw`; `birefnet-portrait` (CPU, ~1 min) gave a clean cut. Try it first. A portrait photo whose shirt reaches the frame edges leaves a hard vertical edge when placed inside a long-form 16:9 frame: fade the cutout's left edge with a CSS mask (`linear-gradient(to right, transparent 0, black 22%)`) or scale it so the edge leaves the frame.
- **The mic is always in the thumbnail: capsule, body, shock mount and boom arm, recognisable as a microphone at 180x320.** `birefnet-portrait` drops it (`system-design-of-ai/05-model-routing`); `birefnet-general` (CPU, 973 MB model in `~/.rembg`, ~2 min at 1600 px) kept it there but on `jensen-returns` kept only the foam tip (a dark blob on the cheek). Always have the vision subagent list which mic parts survived; if any are missing, segment the mic region alone (crop around mic + arm, `birefnet-general`, `only_mask=True`) and union it with the person mask (`tools/thumbnail/mic_union.py`). Crop so the arm keeps its photo edge and place that edge on the canvas edge (the arm runs off-frame); feather only the other side. Place from the HEAD top, not the alpha bbox, which starts at the arm.
- Never run a rembg/birefnet job (~9 GB RAM) beside a Remotion render: on `jensen-returns` the OOM killer took the cutout and the render's browser crashed ("Target closed"). Run it before or after.
- ImageMagick renders some official SVGs blank (Docker press-kit `docker-mark.svg` uses CSS-class fills: a 1.8 KB all-transparent PNG). Rasterise logos for the ChatGPT kit with `vt-python -c "import cairosvg; cairosvg.svg2png(url=…, write_to=…, output_width=1000)"` and check the alpha mean is > 0.

## trailer

- Simplest build: replay the main composition per segment, `<Sequence from={offset} durationInFrames={b - a}><Sequence from={-a}><Main trailer /></Sequence></Sequence>`. Voice, SFX, captions and scenes stay in sync; hide anything that would jump between segments (a running countdown) with a `trailer` prop (`graphql-vs-rest`).
- End a replayed segment 2 frames after its last word when the main's next line starts right after it: the default 8-frame tail caught the next scene's fade and the first caption word (`rag-pipeline`). Start a segment exactly on its first word for the same reason.
- Replaying Main per segment opens each segment on the last frames of the PREVIOUS main scene's fade-out when that scene isn't in the trailer (`vectorless-rag`: the R1 segment began with a ghost of T2's "WON'T FIT" for ~6 frames). Give scenes a trailer flag (a React context set by `Main`'s `trailer` prop) that cuts them 3 frames before their `out` instead of cross-fading, and end a segment at `min(last word + 4, next scene start − 10)` so it never runs into that cut (an empty card showed for the last frames of K2).
- A dark trailer `EndCard` that fades in from black reads as a black flash after a bright HEAD beat (video-inspect `black_flash` 0.13 s). Cut it in; fade only its exit.

## 2026-11-27 · nearest-drivers
- Caption timing: `clamp_ctc` + `retime_onsets` + `fix_starts` all ran cleanly, yet the first 13 words (the whole hook) were ~0.4 s early. Only a word-by-word comparison with the cut voice's CTC decode showed it; the symptom that surfaced it was the music gap check lowering the bed because one word span covered a pause.
- Music clarity: two failures were real SFX-over-word cases (pops on "cell" and "square kilometres"); one stayed after the pop was removed and was Whisper writing the reference as "3-6 km2" and the mix as "three to six square kilometers".
- Shared map motif: crossed 12x7 car rects read as broken shapes in 4:5 stills; round dots read as cars.

## 2026-11-27 · Reel covers use the full 9:16 (`nearest-drivers`)
The spec kept everything inside a 3:4 centre crop, so the covers' top ~250 px was flat background. The rule is gone: badge from y 110, headline from y 190, scene beside the headline and above the mic.

## nearest-drivers-hi: a twin in a different brand (2026-11-27)
- Brand 1 scenes did not re-theme by themselves: hard-coded serif headlines, `C.white` as caption text (near-black in Brand 2), a black logo and accent-coloured "wrong" marks only showed in twin stills. Fix with brand-conditional code and prove Brand 1 stills pixel-identical.
- On the first real Hindi recording the caption tool doubled split words and moved an extra word into the next beat (`absorb`, `place_adlibs`).
- The twin's end card froze on the lean to stop the camera: check the last source frames at the rough cut.
- Long-file Whisper skips Hindi stretches, so the music clarity test flags words that short windows of the mix do transcribe.

## 2026-11-28 · Motion upgrade: WebGL on the PRIME laptop
The first `MapWorld` still failed under `gpu-run` with `--gl=angle` (no WebGL context). Probing each backend: `angle` and `egl` gave none, plain `angle-egl` drew on the **AMD integrated GPU** without a word, `vulkan` and `angle-egl` with `__EGL_VENDOR_LIBRARY_FILENAMES` pinned to NVIDIA used the GTX 1650. `tools/jobs/gl_env.sh` pins it, and `MapWorld` now cancels a render whose renderer isn't NVIDIA. Earlier videos never saw this: their scenes were CSS and SVG, with no WebGL.

## World kits (2026-11-28)
- A packet label that rode its dot covered the nodes at both ends, and a 1 ms packet's label was unreadable. It now parks mid-wire (WorldBase gotchas).
- An overview rendered with `<Freeze>` inside a `<Still>` showed frame 0: most of the world hadn't joined yet. Overviews are full-length compositions rendered on their last frame.
- Sticky actor headers need a backing band, or scrolled rows show between them.
- `CodeCard` read the `//` in a URL string as a comment, greying half the line; it now skips quotes.
- A bot wall blocked one news page in capture. We switched source; we don't work around walls.
- Motion-strip review of the demo found five blockers: a card jump (camera fit a box that resized instantly), a close-up jump (a panel took its room only when it appeared), typed text going backwards (`CodeCard` sliced by a negative budget, so unstarted lines showed almost whole: older videos using it may carry the flash), and two unreadable shots (the 900 px map framing was too narrow for text).
- The strip review under-read type size; full-size stills settled it.
- On brands 2 and 3 the dark "node" wordmark vanished: `nodejs.svg` was missing from the dark-logo tile list.
- Swaps: a sine arc let two neighbouring boxes touch mid-swap, because they cross exactly while they are still rising. Stepping out fully before travelling fixes it (checked by sampling every swap shape).
- A cache miss with a warning mark read as a fault, and a stale value with no visible write read as magic. Miss now shows as the slow trip with a counter; staleness shows its cause.

## Sources-first captures (2026-11-29)
- The first test run drew Wikipedia's focus box 14 px low: the page reflows once scrolled, and the boxes were read in that state while the full-page shot is taken at the top. The creative-director caught it from the contact sheet alone.
- The first evidence flash zoomed to the quoted lines' width and cut the rest of each column line at the right. The close-up now frames the page's whole text column.
- Uber's post has no date metadata, only a printed date; the capture now reads the date beside the headline. Wikipedia's metadata date is the article's creation date, so a date is checked against the page before it goes on a chip.
- `capture_article.mjs` hid `paywall-overlay` elements, which works around a paywall; removed.

## Hook-first opener and teleprompter marks (2026-11-29)
- Testing the held `//` beat on synthetic audio showed `build_edl.py` leaves about 0.05–0.13 s more silence than its target (speech is dilated, then edges snap to frames): a 0.45 s beat measured 0.50 s and a 0.3 s beat gap 0.40–0.43 s. Tightened pauses may run longer than House numbers; not changed here.
- Restoring CAPS casing over a whole script would have lowercased `HEAD`, `SPLIT` and the acronyms of older caption files. `script_marks.py` changes spoken spans only, and only in text that carries a mark.

## Mute-proof hook (2026-11-30)
- Instagram opens muted and Shorts shows no thumbnail in the feed, so the first 3–4 s must carry the promise without sound: hence `pipeline/hook.md` and the Mute test.
- The published safe zones (YouTube and Meta, both ad guides) end text at y 1248. Earlier reels burned HEAD and FULL captions at y ≈ 1470–1484, under the platform UI.
- The `[… | SPLIT | HOOK]` cue block looked like a beat to the parsers: no ID, `/` read as a breath, capitals re-cased. It is skipped now.

## Voice AI latency reel, Prep (2026-11-30)
- `voice_preflight.py` crashed inside numpy: `inspect.cleandoc` was missing because `tools/inspect/__init__.py` shadowed the standard library when a script in `tools/` ran. `PYTHONSAFEPATH=1` avoids it; renaming the package is the real fix and is not done yet.
- A Soniox diagram captured at phone width had labels a few pixels tall; the same element at 1200 px was clean.

## 2026-11-30 · Borrowed room tone desynced the rough cut (system-design-of-ai/13-voice-ai-latency)
Two added pauses reused room tone from source 40 s as extra EDL segments. The voice (`atrim` branches) played them in place, but the picture (one `select` stream) put those frames back in source order and dropped the 8 overlapping ones: video 174.30 s vs audio 174.57 s. Caught by comparing stream durations. Fix in the project: `work/scripts/preview_holds.py` (picture holds the frame). `tools/cut/render_cut.py` itself is unchanged.

## 2026-11-30 · Voice AI latency (#13): replay rewinds and fading world pieces
The motion strips showed a conversation panel going blank on each replay (the rewind clipped its labels too) and a call panel cross-fading out during a camera move. Both were fixed by clipping only drawn content and sliding the panel out. Rule in pipeline/composition.md.

## 2026-11-30 · Voice AI latency (#13): sped-up trailer and ghost SPLIT joins
The 60-second cut ran 67 s at 1x. The shared tools had no speed option, so `speed` was added to the trailer ranges (mix, SRT, caption reference, voice-over-music) and to `render_chain.json` outputs; 1.17x gave 59.46 s. Final QA also found two joins showing a half-grown graphic card with no face: the head layout was cut, but the world still re-framed from SPLIT to FULL inside the segment. Its layout keys now finish 60 frames earlier in the trailer. Rules in `pipeline/trailer.md`.

## SDAI #13 Hindi twin: retakes hidden from every full pass
Three full-line retakes appeared once in all three source transcripts. Two surfaced as 2–4 s caption words ("caller", "bharosa"), one in an isolated chunk scan of the cut voice. One had first been cut as a stray sound: it was the "Lekin" of the kept take. Full and VAD passes on the sped cut voice also dropped whole sentences that chunked transcription heard.

## 2026-11-30 · SDAI #13 Hindi twin, H2
- The Hindi cut was 1.15x but the composition plays `main.mp4` at 1x, so the picture was pre-cut and sped and the timeline segments pointed at it.
- `map_cues.py` and `trailer_ranges.py` crashed when run from `work/`: `english_of("..")` lost the parent folder (fixed in `tools/twin/common.py`).
- `trailer_ranges.py` fell back to the English trailer's beats (the Hindi list used `§` numbers) and wrote no `speed`.

## Tall FULL layouts (2026-11-30)
- FULL beats looked empty: `layout-states.md` said to draw every scene once in a fixed 972x971 square (so it could also live in SPLIT) and to scale a sparse one ×1.35 from the card's top-left (`rate-limiter` AnswerGrid). A 9:16 frame is 1080x1920, so a square fills about half the height, and scaling can't change its shape. Replaced by box-aware layouts (`components/specs/BoxLayout.md`). The older FULL card chrome (`vectorless-rag`: 150 px header, 970 px scene, 200 px footer) used the footer to fill the same gap.
- The fill check passes a tall single object: an old square phone scene scaled ×1.35 measured as full although it ran through the caption band and had no payoff. It finds emptiness, not meaning.

## Twin outputs in the English out/ (2026-11-30)
- One video's files ended up in two `out/` folders, so the twin now delivers beside the English files as `-hindi`. A twin's `render_chain.json` hand-wrote its names, so the tools now ignore those and ask `tools/twin/common.py`.
- A twin whose `project-state.json` didn't parse was silently treated as an ordinary project and rendered into its own `out/` (found by the new render test). `is_twin` now stops on a damaged state file.
- Moving covers would have broken the `thumbnail` entry in the English social JSON; the mover repoints that one value.

## Payoff in view, box checks, prompt-only logs (2026-11-30)
- The StageStack payoff was a world node, so a push either cut it or had to hide it. It is now drawn in screen space.
- FlowLanes' rows crossed on the way to columns; dimming one lane only disguised it. Two legs through opposite corners keeps them apart, proved by a test.
- The pixel fill check passed the old x1.35 square. Measured boxes (not pixels, not vision) fail it on the caption band. First run read every box at y -999000: the render page offsets the composition.
- The log hook took subagent reports and task notices for prompts. Simply skipping them would have lost the tokens of the turns they wake, so those are added to the last entry's footer.

## Hindi captions: English numbers (2026-12-01)
- A Hinglish read with English numbers broke the captions: the number tables were Hindi only, Whisper split "40" ",000" and "GPT" "-5", and wrote 1,008,000 for "one lakh eight thousand" (B07 showed "1 008 000"). The tool now knows English numbers, joins touching pieces, and fills a number or misspelled-English slot from the script, flagged `check`. A Devanagari word is never replaced.

## Beat holds without breaking sync (2026-12-01)
- Zoom System Design #1 had four `//` beats recorded at 0.19–0.33 s. `hold_inserts` puts source silence out of order, which desyncs the `select` picture. Room tone added to the cut voice plus the same frame offset in `setpts` kept both streams at 5075 frames.

## 2026-12-01 · Zoom #1: face hidden behind a SPLIT card scene
The WhatsApp analogy scene was wrapped in an opaque full-frame fill (and `Transit` defaulted to the page background), so the docked head never showed during a SPLIT beat. Stills of that scene were looked at several times, and two vision passes missed it, because a card on a plain page looks finished. Check every SPLIT beat for the face, not only for the graphic.

## uber-live-location (2026-12-02): Brand 2 map + canvas reel, Hindi Brand 1 twin
- The prompt's `## 60-second cut (= trailer, both languages)` was missed until the end: read every section of `script.md` before Deliver.
- A twin links the English `src/`: every English scene must read optional data (`HOLDS[i]?`), avoid `at('…')` string calls (the gate counts them) and branch on `BRAND` for dark-only pieces; a sped Hindi trailer also needs `speed` in the exported ranges.
- State switches should be hard cuts when a HEAD beat covers the world, and a world that re-appears after HEAD mounts as its card (`cut: true` in its layout), or a full-frame stale canvas slides over the face.
- Cell grids sized for one zoom leave an untinted strip when a later beat zooms out or pans: size the grid for the widest framing.


## Token audit (2026-12-04): long sessions and vision-qa, not code writing

Four delivered videos, EN + Hindi, from transcripts: weighted USD 203; `log.md` footers showed 100. Cache read was 62%. Two multi-stage sessions (context to ~700k) were 55% of the total; `vision-qa` 29% (56 runs, 642 Opus calls); reading docs 15%; layout fix loop 12%; scene TSX writing 1%. Footers lost subagent usage written before a wake-up (the scan restarted there) and whole sessions whose first prompt had no `projects/` path; `work/metrics` records were empty because each was made inside the stage's only turn. Fixes: `context_guard.py` (200k warn, 300k hand off), `stills_sheet.py` + one-turn reads + two passes for `vision-qa`, wake-up scans from my prompt, project matched by folder name, records refreshed later. Capping context at 200k would have saved at most 25%.

## Layout engine (2026-12-04): compute first, then render
- Three bugs, one cause: rects were guessed. A 192 px right rail applied to the whole frame centred the hook on x 476; the headline and the graphic under it didn't know each other's height; two framings had different margins. Now chrome is centred on 540, rails apply by zone, `column` hands out rects and a geometry lint reads the real ones.
- The first real probe flagged every `HookStack` visual for a 0 px bottom gap: the undrawn visual slot was judged like a card. Hand-written test boxes had never filled it. Slots are now marked.
- Balanced lines are not the same as good lines: "100 people on Zoom. Why / doesn't your wifi die?" beat the author's break, whose ratio was over 1.35. A third line costs size (the 32% height cap).

## Brand 4 "Crimson" (2026-12-04): a red accent on a red room
- When the accent is red and the punch page is red, every `accent` mark on a punch scene disappears. Semantic tokens (`accentFill`, `accentOnPunch`, `fadeOnPunch`, `good`, ...) take brands 1–3's exact old values, so a 63-preview pixel diff against main proves they did not change (0 stills beyond GPU noise of ≤ 7/255, re-checked with `still_diff`; the first "0 px" came from a blind diff) while Brand 4 gets cream.
- Which flags are new and which are old: an edge-structure diff of Brand 3 vs Brand 4 (colours ignored) separated existing clipping bugs from Brand-4-only ones (CustomerBurn's leaving figures at 1.46:1) without a model.
- The first hook still was empty under the headline: PipelineLanes faded and grew from keys at frame 0, so at frame 0 it was invisible. Hook visuals are keyed before frame 0.

## Geometry lint 01 (2026-12-04): the diff that saw nothing
- The Brand 4 proof script diffed stills with PIL `ImageChops.difference(...).getbbox()` on RGBA. `getbbox` reads only the alpha band, so opaque stills always matched: a real fix showed "0 stills differ". Caught only because a deliberate change came back 0. `tools/qa/still_diff.py` diffs in RGB with a noise tolerance (two renders of the same code differ by up to 7/255) and has a test that an opaque colour change is caught.
- Rule of thumb: a "nothing changed" proof needs a positive control (a known change must show up) before it is trusted.
- Five pre-existing clips and overlaps fixed: chips anchored to the line they label (DeadlineLane), numbers fitted to their tile from the widest value so a count never changes size (CounterPair), a moving chip drawn under its target so it never covers a label (RoutingLadder), a missing colour (BrowserWait title), a bracket moved below its axis labels with a dark mode (PipelineLanes).

- 2026-12-04 · system-design-of-ai/14-agent-memory (Cut): the wave came between "Bye bye" and "sayonara" and the arm went to the phone right after the last word, so the usual 1.25 s tail would have shown the reach; `last_out` was set 0.27 s after the word.

## 2026-12-04 · picture map of a 1.05x cut (system-design-of-ai/14-agent-memory)
The previous episode ran at 1.00x, so its `picture_segments.py` used `edl_picture.json` frames directly. At 1.05x its end assert failed (5198 vs 4950 frames): output frames must be divided by k.

## 2026-12-05 · Hindi twin picture speed and cue anchors (system-design-of-ai/14-agent-memory-hi)
`picture_segments.py` repointed the segments to the pre-sped picture but left `k` at 1.1; the composition played each segment at 1.1x again. Only the direct sync check showed it (offsets of 3-4 frames instead of a constant 1). Two anchored cues in reversed order also stopped a render, `backdrop.jpg` was missing for the first one, and an anchor on a later word stretched a red-room punch to 3 s.

## 2026-12-05 · stale flag stills and a red mark on red text (system-design-of-ai/15-ai-math)
A paper printed the quoted sentence in red, so the red evidence marker hid it; `EvidenceCard` got `shot.underline`. After the fix, visual QA failed the new render because `keyframes/` still held flag stills from the previous one.
CI lacks the downloaded ink strokes, so the first `RoughPaper` push failed the scaffold type check: `scaffold_remotion.py` now skips it (and `_preview`) until they are fetched.

## 2026-12-05 · Hindi twin config and trailer joins (system-design-of-ai/15-ai-math-hi)
`tsc` failed on a missing `config/hook.json`. The English trailer's last range uses `cutBefore(B15.so)`; the Hindi cut had no picture cut there, so it opened two seconds early, inside the previous sentence, until a segment edge was added at the sentence start. Amounts heard as "black" for "lakh" were fixed by taking those two words from the chunked Whisper pass, not by editing captions.

## 2026-12-06 · Parallel job lanes (`toolkit/parallel-jobs`, unproven)
`batch.sh` lanes, `machine.json` concurrency, the overlapped render chain and the `--segments` cache shipped without a proof run. **First run with lanes**, the next edit's sessions check and log here:
- [ ] Two `gpu` jobs never overlap: `nvidia-smi` during the batch shows one compute or Chrome job (the status files' `started=` and `seconds=` agree).
- [ ] No OOM: no `logs/render-oom.log`, no OOM line in a `.log`, `dmesg` quiet.
- [ ] Delivery `ffprobe` (codec, size, fps, duration) and loudness look like earlier videos.
- [ ] A `--segments` join's frame count matches the composition (no fallback line in `logs/render-segments.log`).

## amazon-ergo (news short, Deliver)
- `render_chain.sh --segments` re-renders everything when a global caption/head change makes every segment stale, and its re-render crashed once: render in full (4.5 min) instead.
- HEAD captions at y 1200 sat on the chin of a face spanning y 800-1225: put captions below the face box from `inspect` (`face.box`) and keep FULL captions below the graphic (y 1400).
- SystemCanvas nodes can now `out` at a frame (also edges): hide off-frame nodes before a later camera shot instead of fighting slivers at the card edge.
- Whisper word starts run ~0.2 s earlier than CTC timeline starts, constant start/middle/end: that is bias, not drift.

## amazon-ergo-hi (first twin of a news short)
- Hindi recording had 6 retake zones; cut ranges came from Whisper word times + 10 ms energy runs (quiet >= 80 ms), then verified with a second Whisper pass on the cut voice: it found a missed duplicate (B11).
- `voice_over_music` clarity FAIL on Hindi was spelling variance (same words from voice, mix and mp4); report the verdict and the evidence.

## 16-loop-engineering (cut)
- measuring a `//` pause back from the onset stopped at a breath, so room tone was added to pauses that were already long (0.9 s gaps). Rule in take-selection.md.

## 16-loop-engineering (A/V sync shipped broken, 2026-12-08)
- The face was wrong for almost the whole video: `scripts/picture.py` wrote `public/main.mp4` already cut and sped, while `lib/Head.tsx` (copied from an earlier video) sought it by EDL `srcIn` at 1.05x, cutting it twice. Past ~77 s the seek ran off the file and the face froze.
- Voice was right (lag 0), the rough cut was right: loudness, music, mute and vision QA all passed. No sync check ran ("A/V sync not separately checked" was logged) and `record-final-qa pass` was accepted anyway.
- The old sync tools could not have run: `qa_sync2`/`qa_audio_lag` read timeline keys `speed`/`outIn` that `build_timeline.py` no longer writes; `qa_sync_direct` needs `config/qa_sync.json` and `clips/main.mp4`. Hence `tools/qa/av_sync.py`, which needs only the rough cut, run by autopilot and the motion tests.
- The motion tests had the voice muxed in, but only still strips were reviewed.
- `build_timeline.py` ignored held frames (punch-ins up to 18 frames early); holds lived in a project script. Both are now in the tools.
- The end-card tail held unrelated frames (`Freeze` over the video), and the card hid the real wave; fixed with a still of the last frame and the card on the chest.

## 16-loop-engineering Hindi gate (2026-12-08)
- `plan.ts` had six English frame numbers in the layout keys and one in a kicker; the twin shares the code, so they would have mistimed the Hindi video. A dropped Hindi beat also had no way to map its cues.

## 17-self-hosting-llms (2026-12-08)
- Hindi DeepFilterNet ran out of GPU memory on a 5+ min file; expandable segments fixed it.
- sglang.svg had no viewBox and was cropped in the tile.
- Final inspection of the twin found the rejected "chat 3" block resting outside the frame and a half-cut card above the deal cards. Both were in the English render too; earlier stills missed those frames. All four videos were re-rendered.

## whatsapp-e2ee (2026-12-12)
- av_sync read one point as -788 frames: a small dimmed SPLIT head matched a lower-contrast wrong frame. It now normalises contrast as well as brightness.

## uber-surge-pricing autopilot audit (2026-12-13)
- 14 h wall clock, ~$24 list price. 4 h waited on a Hindi rough-cut gate (fixed by #67), 3 h 43 m slept on usage limits; Compose cost ~$7.4 over 4 runs handing off at 200–215k context.
- Three productive Compose handoffs were counted as a CONTINUE loop and woke a repair: a CONTINUE is now a stall only when no work file changed.
- Deliver made 7 Claude runs; 3 were cover fix batches (re-render, vision-qa, fix). Fix rounds now re-render the changed cover in the session.
- The Hindi gate failed on "gyara" for "eleven" and "search hyper lokal" for "surge hyperlocal": Hindi number words and a twin-only spelling fold; a short line's window can now reach back 3 words.
- S4, S5 and S7 were 403/404 live; the Wayback snapshot (main URL, then backup) captured all three with exact quotes.
- Stage sessions opened 57 made images (31 in Compose); each stays in context and is re-sent every turn. read_guard.py now blocks images in work/ and out/ in the main session; subagents (agent_id set, proven live) still read them.
- CPU fallback measured on the same machine: Whisper large-v3 int8 words identical (44 s vs 16 s per minute of audio), PaddleOCR 30/30 frames identical, CTC identical.
- video-inspect VLM hints only on flagged scenes: English final 20.7 → 11.5 min, all 155 flags identical. gpu_or_cpu.sh first counted warp-terminal (215 MB) as a busy GPU; busy now means < 2000 MB free.
- Autopilot, Compose (vector database): one -2 frame point in a motion clip failed the whole QA batch; 30 frames around it read 0. av_sync now re-reads an off point on its neighbours.

## Autopilot token cut (2026-12-15, branch toolkit/autopilot-token-cut)
- Estimated from uber-surge-pricing `log.txt`: a fresh run's setup is ~50–90k tokens (the shortest runs cost $0.32–0.52, nearly all setup). Resume skips it only for a `WAIT_BATCH` continuation with context < 120k and gap ≤ 240 s (or context < 90k).
- Compose's $6.3 of ~$8.4 is three `CONTINUE` runs at 160–200k context: resume cannot help them (context above the cap); only a smaller context or a lower handoff point would. Not changed here.
- Stage runs now read `pipeline/autopilot-stage.md` (1.6 KB) instead of the 10 KB driver doc; the Runs table counts Reads of the driver doc (expected 0).

## video-inspect crashed on a 2-frame last scene (2026-12-16)
- Deliver QA of Chunking ep 19 exited 1: `t0 + 2/30` of a ~2-frame last scene was past the end, ffmpeg wrote no keyframe, then OCR and face failed on the missing file. Grab times are now clamped inside the scene.

## Hindi twin edited the English hook (2026-12-17)
- Chunking ep 19 twin: the Hindi headline said "CUT", the linked `hook.tsx` had `accent="CUTS"`, and the fix in `work/remotion/src` changed the English file. `setup_remotion.py --verify` caught it at QA; reverted by hand. Open: let the hook accent come from `config/hook.json`.

- 2026-12-18 data-03-ingestion-20-hi: B04, B06 and B14 had inner quotes, so `script_beats` kept only the quoted words and the rest of each beat was captioned as ad-lib (raw Whisper spellings). Captions ran on a quote-free copy of the script.
- Same twin: chunk edges doubled words ("kuch KUCH"), and spoken English lines were missing from the captions until re-probed per clip. "Page twelve of fifty" came back as "1250" until a number-words prompt; a lone "LLM" would not re-transcribe.

## Codex sandbox could not start (2026-12-18)
- First live probe of the failover: hooks fired and the run exited 0, but `ls` failed with `bwrap: setting up uid map: Permission denied` (Ubuntu 24.04 restricts user namespaces). Fixed with the `bwrap-userns-restrict` AppArmor profile; setup step in `pipeline/provider-failover.md`.

## Hybrid search ep 21 mute test (2026-12-18)
- Compose's 540×960 motion clip failed headline contrast because normalised OCR boxes were converted to 1080×1920 pixel coordinates before sampling the smaller still. The contrast crop now uses actual image dimensions, with the same 3:1 threshold. Re-evaluation of the saved OCR and stills passed all checks.

## Hybrid search ep 21 frozen frame sync (2026-12-18)
- Deliver's lone 15 s sync failure was traced by pixel registration to a declared hold at source frame 1038 that displayed frame 1039. Applying the moving-segment playback lead to the hold caused the mismatch. Selecting the exact frozen source frame restored the 38-point final sync pass.

## Hybrid search ep 21 Hindi cue freshness (2026-12-18)
- Re-running twin setup refreshed the copied `cues.json` after mapping. The render freshness check rejected it. Re-mapping regenerated identical frames for all 78 cues and the same B08 flag; the freshness check passed.

- Hybrid search #21 Hindi H2: voice-over-music gap/master passed but Whisper produced 22–25 s collapsed segments in the mix control and a 22 s segment in voice baseline. Added an explicit 10 s bounded ASR retry using the same model, overlap and controls across every pass. Preserve the initial failure report and retain the word-loss criteria.
- Hybrid search #21 Hindi H2 bounded retry: the main differences were mixed Latin/Devanagari spellings. The 50 ms control also cancelled itself when windows advanced with the shifted audio. Apply perturbations per window and use one generic writing-system prompt on all Hindi passes. The corrected check remains pending.
- Hybrid search #21 Hindi H2 corrected control run: the final three flags were episode/एपिसोड, यूज़/use, इट/it. Exact learned dictionary equivalents in the same timing window clear recognition spelling differences without dropping the repeat-pass checks. Saved transcript replay passed; fresh voice QA queued.

## Reranking ep 22 autopilot (2026-12-21)
- Compose yielded its stills + motion-test batch with `--then-next`, so the driver marked Compose done, ran Deliver (A/V sync on a missing video, waived) and started Hindi H1 on an undelivered English video; the twin gate refused twice. Fix: `tools/autopilot.py` refuses `--then-next` before the motion gate and never waives a missing render. Also: `render_chain.json` copied from ep 21 V2 kept its output name; the motion clip "filter" was 13.8 s (limit 8 s).
- Standalone Hindi twin run (ep 22-hi, 2026-12-22): it started before English was final; the gate refused, repairs gave up ("driver change outside scope"), then the refusal was waived after 3 min and Compose went on. Now `twin_problems()` runs before each twin stage and `STRUCTURAL` failures stop the run (tests/test_autopilot_twin_gate.py).
- Reranking #22 Hindi final inspection detected eight single-frame dark flashes, including the rank-climb frame already flagged in motion QA. The outgoing node disappears on the same frame that the incoming node starts its zero-opacity pop-in. Retiming cues moves both boundaries together; the shared English transition needs repair before the twin is re-rendered.

## claude-5.6 one-frame flashes at hard cuts (2026-12-22)
- Seven hard cuts and B22 showed one frame of the next take in the old layout: the scene starts on the word's timestamp, but the cut changes take 1-2 frames earlier. `geo.ts` (`HOLDS`, `pictureAt`) holds the old take until the scene starts.
- Deliver batch: a check that is expected to fail (the mute test, over a waived logo) goes last, because the first failure stops every later job.
