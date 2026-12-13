# Web capture (screenshots and screen clips)

**Goal:** Claude takes every web still a video needs itself, with Playwright: sharp, clean, and already knowing where the important words are. Captured first, cheaply, by script; **then** the creative-director places screenshots, from what actually got captured (`pipeline/visual-grammar.md`, Evidence). I only supply what's private or behind my own login, in `assets/`.

**When:** Stage 1 · Prep, after transcription. A still a later beat turns out to need: add it to `## Sources` and run `--only`.

## Sources (`script.md`)
My prompt carries them (`templates/editing-prompt.md`); save the block into `script.md`. Cues cite them as `[S2]`.
```
S2  https://www.uber.com/blog/...
    quote: "every active car in memory"     ← exact text or number to find on the page
    beat: 4 · use: proof · priority: must   ← use = proof | visual | context
    backup: https://github.com/...          ← optional second source for the same fact
```
- Also: `backup-quote: "…"` when the backup words it differently · `view: mobile | desktop | split` · `priority: must | nice`.
- `use: context` is background only: logged, never captured. Without `use`, a source with a quote is `proof`, else `visual`.
- **Search only for a source written `find the source: <the fact>`**: find the original page, write its URL into `script.md`, then capture. Otherwise use only the URLs given.
- An older script's `## Web captures` table is still read (rows become `visual`; only quoted text in "Focus on" is searched for; clips are recorded by hand).

## Capture (`tools/capture_sources.mjs`)
One exact command; **no model reads the pages.** It's the cheap tier: a Prep batch job (`pipeline/delegation.md` §5), no LLM runner. From `work/`:
`node "$(git rev-parse --show-toplevel)/tools/capture_sources.mjs" ..` (`--viewport desktop` for long-form; `--color-scheme dark` on a dark brand; `--only S2,S5` or `--force` to recapture; `--parse-only` checks the section).
- A plain re-run after a completed capture of an unchanged script exits 0 and captures nothing.
- One browser. Viewport: mobile 430x932 (default), desktop 1440x900, split 1200x900, at scale 2.
- Waits for network, fonts and lazy images; hides cookie banners, pop-ups, chat widgets, sticky bars, ads and video players, never a paywall. **Never alter the content:** no edited text, numbers, dates or headlines.
- **Quote:** matched across links and text nodes, whitespace, quote marks and dashes normalised, never inside a longer word or number. No exact match: its first 6 words (never dropping a number), marked `prefix`: **compare the page's wording before showing it.**
- **Shot:** headline to quote when they're ≤ 2200 CSS px apart; else the block around the quote plus `<id>….head.png` (headline, date). Without a quote: the first screen.
- **Boxes** (`<id>-<slug>.boxes.json`, image px): `rects` (one per quoted line), `quote` (their union), `headline`, `imgW`, `imgH`, `title`, `canonical`, `url`, `capturedAt`, `sentence`. `EvidenceCard`, `ArticleWall` and `ScreenshotKenBurns` take them as they are; `canonical` feeds the `UrlPill`.

**Status, from page checks only:**
| Status | Means |
|---|---|
| `ok` | captured; the quote, if any, is on it |
| `blocked` | HTTP 403/429/503, a captcha, "access denied" or "verify you are human" page, or an empty body |
| `paywall` | a paywall marker or gate text and no full quote (cut off before it) |
| `text-not-found` | the page loaded; the quote isn't on it |
| `error` | no page to judge: other HTTP errors, a timeout, or `find the source` not resolved yet |
| `not-captured` | `use: context` |

Not `ok`, or only the quote's first words matched (`quote_found: prefix`), and there's a `backup`: it's captured at once, both tries are recorded (`attempts`), and an exact match wins. `quote_missing: true` = no try had the whole quote.

**Archive:** no live try `ok` and one was `blocked` or `error` (403, 404, timeout): the newest Wayback snapshot (`web.archive.org/web/2if_/<url>`, no toolbar) of the URL, then of the `backup`. `archived: true`, tile `S7 · ok · archive`; its `used_url` (the archive address) goes on the `UrlPill`, and the flag says the still is an archived copy. `--no-archive` skips it.

**PDF sources** (a `.pdf` URL, a download, or `application/pdf`): the browser's download is saved as `<id>-<slug>.pdf` and `tools/capture_pdf.py` (poppler) finds the quote on any page, renders its paragraph 1200 px wide with the same `boxes.json` (+ `pdfPage`), and page 1's title as the head file. Same statuses; a quote in no page is `text-not-found`.

**Outputs** (`projects/<name>/work/captures/`; per project, no shared cache; never in `assets/` or `raw/`)
- `manifest.json`: per source `{id, url, used_url, status, reason, file, boxes, head_file, title, outlet, date, quote_found, quote_missing, beat, use, priority, attempts}` (PDF: also `pdf`, `page`). `date` is what the page's metadata or headline area says: check it against the page before it goes on a chip.
- `captures.md`: one row per source (its block is rewritten each run; add hand-taken stills and clips below it, same columns).
- `contact.png`: every capture on one sheet, labelled (`S2 · ok`, `S5 · blocked`), focus boxes drawn.
- A **Hindi twin** reuses these files and never re-captures (the script refuses).

## By hand (what the script doesn't do)
- Element screenshots of a chart, code block or pricing row, a scroll-through (`fullPage: true`, panned with `ScreenshotKenBurns`), or personal data to blur (on a copy): a short Playwright script in `work/captures/`, same clean-page rules, ~24 px padding, `deviceScaleFactor` 2 (3 for small elements; zoom ≤ 2x). Bigger text on a dense page only while it still looks like the real page.
- **Element crops by default** (2x); a full page only when the prompt's Web captures row says "full page" (`full_page_ok` in `work/captures.json`, `pipeline/fill-check.md`). A per-project capture script appends its images to `work/captures.json`.
- **Evidence goes on the evidence:** when a beat points at a fact inside a capture, crop to that paragraph and mark the sentence itself with the evidence underline mark (`components/specs/EvidenceCard.md`, `underline`; SDAI #15). Never float a separate badge over the page.
- **Screen clips:** only for something that has to move (an interaction, typing, an animation). `recordVideo` at scale 1, ≤ 8 s, re-encoded to the project's fps on the GPU.
- Fetching a page's text (to find a sentence or number) is fine with any web tool; the screenshot comes from Playwright.

## Limits
- Public pages only. No logging in with my accounts unless the prompt says so.
- Paywalled articles: only what shows before the paywall.
- No photos of real people as stills (crop to the text; `QuoteCard` handles quotes). No video frames from other creators' videos.
- **A block is a stop, never a workaround** (no user-agent spoofing, no captcha solving, no hiding a paywall). Take the backup, then the fallback order (`pipeline/visual-grammar.md`), and flag it in the summary (`work/autopilot/flags.md`) so I can supply a screenshot later.
- Market charts: re-draw them from the numbers with `LineChart`; the source page is only the evidence beat.

## QA (cheap: statuses, one sheet, then only what's used)
1. **The page checks:** read the script's summary lines. Resolve every `error`, `prefix` and outside-the-width note.
2. **One look at `contact.png`:** no banner, pop-up, ad or spinner; images and fonts loaded; each box on its words. The creative-director does this look at storyboard time; don't repeat it.
3. **Only the captures the storyboard uses**, each at the size it will be on screen (a 972 px card: `ffmpeg -i <file> -vf scale=972:-1 check/<id>.png`, cropped around the box if tall): text readable; headline, outlet and date visible (the `head_file` counts); content unaltered; private data blurred.

Never open every capture, and don't draw check copies of boxes. Final QA sees evidence beats in the normal motion strips (`pipeline/qa.md`); there is no separate capture review.

## Gotchas
- Headless (autopilot) stages may use WebSearch/WebFetch for `find the source` and `python3 tools/fetch_source.py projects/<name> <url>` for a file that isn't a page (saved to `work/captures/downloads/`); never `curl`/`wget` (unapproved).
- Some pages reflow once scrolled (Wikipedia: boxes 14 px low). Measure boxes in the state the shot is taken in: back at the top.
- SVG figures shrink to unreadable at 430 px wide: take that element at desktop width (1200).
- A proof beat that needs two phrases from one page: add `also-quote: "…"` lines under the source; `boxes.json` gets `extra[]` (own rects) and the shot grows to hold them.
- Report the capture count from `manifest.json` (`2/3 ok · S3 text-not-found`), never from `captures.md`; name hand crops separately (SDAI #16).
