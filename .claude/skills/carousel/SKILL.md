---
name: carousel
description: Turn a reel's script.md into a 6–8 slide Instagram carousel (1080x1350 PNGs + PDF, caption, alt text) in out/carousel/.
argument-hint: <project>
---

# Carousel (4:5, 1080x1350, 6–8 slides)

The reel's "carousel twin": the same points as the script, as swipeable slides people save. Runs **only when asked**: the prompt asks for a carousel (then inside Stage 4 · Deliver, `pipeline/stages.md`), or I run `/carousel` myself. Never otherwise. Read `CLAUDE.md`, `brand.md` + the video's `brands/brand-N.md`, `pipeline/carousel.md` and `components/specs/Carousel.md` first; `brand.md` wins. Choose any other components from `components/index.md` first.

**Input** (teleprompter marks never reach a slide: read spoken lines through `tools/script_marks.py <script> --clean`)**:** `projects/<project>/script.md` and the logos it names (from `icons/`). If `<project>` is missing or has no `script.md`, stop and tell me.
- Never invent a fact, number or claim the script doesn't say. Shorten its wording; don't add to it.
- Use the script's glossary spellings exactly. Captions-style fixes from `log.md` (intended words over misspoken ones) apply here too.
- Never touch `raw/` or `assets/`. A new logo goes in `icons/logos/` with a row in `icons/icons.md` (source, license, today's date); reuse listed ones.

**Slide plan (6–8 slides)**
- **1 · Hook:** the reel's opening question or claim, biggest type.
- **2 · Problem:** what breaks without the concept.
- **3 … N-2 · One idea per slide:** the solution, key terms, how it works. It may carry a small diagram, a code block or a logo.
- **N-1 · Recap:** 3 bullets max.
- **N · CTA:** "Save this for your interview" + the follow handle.

Merge script sections to fit the count; a 13-section script still makes ≤ 8 slides. Order follows the script.

**Steps**
1. **Outline.** Write `work/carousel/outline.md`: per slide, its type, the exact on-slide text with a word count (≤ ~25), the highlight word(s), and a visual note. Add the draft `caption.txt` and alt text at the end. Don't stop: list it in the summary (`work/autopilot/flags.md`) for me to review later.
2. **Look.** Build the renderer (`components/specs/Carousel.md`) and render slide 1 only to `work/carousel/stills/01.png`. Open it and check it yourself (vision subagent), fix what fails, then go on: no stop, listed in the summary.
3. **Render.** Render every slide to `out/carousel/01.png … 0N.png` in one bundle (`renderStill` in a loop). Build `carousel.pdf` with `img2pdf` (lossless, page = 1080x1350), and write `caption.txt` and `alt-text.txt`.
4. **QA:** `pipeline/carousel.md` → QA, every PNG looked at by the vision subagent (`pipeline/video-inspect.md`, Vision subagent). Fix and re-render any slide that fails, then re-check it.
5. **Log** the run in `log.md` (`pipeline/project-log.md`) and report the files plus anything not done as specified.

Rendering is a heavy job (`tools/jobs/batch.sh`); run PDF assembly and file moves directly (`pipeline/delegation.md`). The slide code, layout and every visual judgment stay with Opus.
