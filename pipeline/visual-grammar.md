# Visual grammar

**Goal:** what a line is about decides which visual fits it. The creative-director follows this when it storyboards and when it reviews. `CLAUDE.md` and `brand.md` win. Worlds: `components/worlds.md`.

## Rules
- **Rule 0, real before metaphor.** Show the real thing first (real code, a real map, a really captured page, official logos, the real number). A metaphor comes after, and only if it adds something.
- **One spine world per video**, chosen before any beat. A reel uses at most 2–3 worlds in total; HEAD beats are the breaks between acts.
- The spine is built up across acts and revisited. It is the recap's picture and, via its overview, the thumbnail or carousel scene.
- **Default spine:** the series file's `**Default world:**` line; else the format's skill; else this table, applied to what most beats are about. The prompt's or script's `**Spine world:**` line wins.

## Mapping
| The line is about | Show | Where |
|---|---|---|
| Data moving between services | packets on edges, speed = latency | `SystemCanvas` |
| Request and response between parties | messages between lifelines | `SequenceWorld` |
| Code changes | token-level morph, new lines focused | `CodeMorph` |
| An algorithm step | pointers, compare and swap, code line in sync | `DataStructureCanvas` |
| Location or distance | the real map | `MapWorld` |
| A news claim | the captured page, the sentence marked (Evidence, below) | `ArticleWall` |
| Cost before vs after | a split with ₹ counters | the spine world (node counters), or SPLIT with `CounterPair` |
| A huge number | a counter plus one physical comparison | in the spine world |
| A list of 3 | build the 3 into the world, one as each is named, never bullets | the spine world |
| Failure | the failure state inside the world, not a stamp card on its own | the spine world's states |
| An analogy | a short separate world that morphs back into the spine world | any |

## Evidence (screenshots)
- **Only on proof beats**: an attributed claim ("Uber says…"), a number, news, docs, pricing; only where `work/captures/manifest.json` says `ok`. Explanation beats belong to the worlds.
- **3–5 screenshots per reel at most** (fewer is fine). `use: context` sources are never shown.
- Each is a **1.5–3 s evidence flash**: zoom to the focus box, a highlighter sweep timed to the spoken words, back. An `EvidenceCard` inside the current world (its `hud`), so the world doesn't break; in a news video, `ArticleWall`.

## Fallback order (follow it in order)
When a proof beat's capture isn't `ok` (the backup failed too):
1. **The real thing instead of the page:** a number is an animated counter or bar with a small `SourceChip`; code is `CodeMorph`; a product is its official logo plus a capture of its public homepage.
2. **The fact inside the spine world:** the number lands on the right node or element, with a `SourceChip`.
3. **Direct quotes only:** an animated `QuoteCard` (highlighter synced to my voice, publisher logo, date) in my brand, never imitating the site's look.
4. Otherwise no evidence visual: a `SourceChip` in a corner while the world carries the beat.

A chip or card cites only a page that supports the fact. A `blocked` or `paywall` page may be cited if I gave it as the source; a `text-not-found` or `error` page may not: flag the fact to me instead.

**Never a paragraph of plain text on screen.** Apart from captions and a direct-quote card, at most ~6 words of on-screen text per element (a captured page is a picture, not on-screen text).

## Anti-patterns (flag every one in review)
- Bullet cards.
- A new card every beat.
- A logo floating on its own.
- A plain text card standing in for a page that didn't capture.
- Text that only repeats what I'm saying.
- A world built and then thrown away after one beat.
