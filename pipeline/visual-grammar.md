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
| A news claim | the captured page, the sentence marked | `ArticleWall` |
| Cost before vs after | a split with ₹ counters | the spine world (node counters), or SPLIT with `CounterPair` |
| A huge number | a counter plus one physical comparison | in the spine world |
| A list of 3 | build the 3 into the world, one as each is named, never bullets | the spine world |
| Failure | the failure state inside the world, not a stamp card on its own | the spine world's states |
| An analogy | a short separate world that morphs back into the spine world | any |

## Anti-patterns (flag every one in review)
- Bullet cards.
- A new card every beat.
- A logo floating on its own.
- Text that only repeats what I'm saying.
- A world built and then thrown away after one beat.
