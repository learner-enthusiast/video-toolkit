# Trailer

**Optional, off by default:** make a trailer only if the editing prompt or `script.md` asks for one (names a trailer, or has a `## 60-second cut`). Otherwise skip this file: no composition, render, SRT, QA or `trailer_*` social field.

**Goal:** when asked, exactly one short-form cut. Never two different short cuts.
- **Reel (main video ≤ 2:59):** rendered once, portrait 9:16 (1080x1920). No landscape version.
- **Long-form (main video > 3:00):** rendered twice from the same approved timeline: one landscape (16:9), one portrait (9:16).

**Cut**
- **Which cut:** if the prompt defines a short cut (e.g. a "60-second cut" with a beat list), that cut IS the trailer: use the prompt's length and beats. A trailer asked for without a beat list gets the default below. Never ship both a prompt-defined cut and a default trailer.
- Default trailer: length 30–60 s (15–20 s when the main video is itself a reel). One idea: the problem, the payoff, and a reason to watch the full video.
- The trailer opens on the hook, with no greeting: the boldest line or result, with the text hook (`CLAUDE.md` → House numbers). The series tag appears only on the end card, never spoken at the start.
- Reuse beats, graphics and word timestamps from the main edit. Don't re-pick takes.
- Close per `CLAUDE.md` → House numbers (reused from the main edit), then a short `EndCard` (≤ 2 s) that points to the full video.

**Formats**
- **Portrait** (1080x1920, 30 fps; every video): follow the `/reel` rules for framing, big captions and safe zones. If the source is landscape, use `components/specs/FaceTrackedCrop.md` for talking-head beats and stack me on top of the screen for screen beats. Never stretch.
- **Landscape** (1920x1080, 30 fps; long-form only): the main video's framing and caption style.
- Long-form: build both as separate Remotion compositions sharing one beat list, so a change to the cut updates both. Reel: one portrait trailer composition.

**Deliver**
- Render and encode per `render.md`, each with an SRT (`subtitles.md`). Reel: `out/<name>_trailer_9x16.mp4` only. Long-form: `out/<name>_trailer_16x9.mp4` and `out/<name>_trailer_9x16.mp4`.
- Every trailer render goes through `qa.md` like the main video.

**Gotchas**
- Replay Main per segment with nested `Sequence`s; hide anything that jumps between segments with a `trailer` prop.
- End a replayed segment 2 frames after its last word if the next line follows at once; start it exactly on its first word.
- Trailer flag cuts scenes 3 frames before `out`; end a segment at `min(last word + 4, next scene start − 10)` to avoid ghost frames.
- Cut in a dark trailer `EndCard` (a fade-in reads as a black flash); fade only its exit.
- Sped trailer: `speed` in `audio/trailer_ranges.json` + `render_chain.json`; ranges stay at 1x, SFX times ÷ speed, end card 60 × speed frames.
- A cut into a layout change needs `cut: true` on the head key and the world's re-frame moved before the segment, else a ghost SPLIT card shows.
- Grep `script.md` for a `60-second cut` section : a prompt's cut IS the trailer (full lines). No section and no trailer request: none.
- A cut inside a beat (e.g. a beat's first two sentences) is not supported by `trailer_ranges.py`: write the range from the timeline word frames (`min(last word+6, …)`).
