# World kits

Read this **before** `components/index.md`. A world is one stage a whole act (or video) lives in: one mounted component on a big canvas, moved with `camera()`. Which world fits a line: `pipeline/visual-grammar.md`. Shared base (framing, shots, states, packets): `components/specs/WorldBase.md`.

Import `shared/worlds/<World>/<World>` (MapWorld: `shared/MapWorld/MapWorld`; StageStack: `shared/StageStack/StageStack`). Content is a data file in the project; `at` fields are cue frames. Never hand-place a world's content in JSX.

| World | For | Data | Focus ids for `shots` | Scaffold / prep | Spec |
|---|---|---|---|---|---|
| **SystemCanvas** | system design, Redis, Kafka, any architecture | `SystemData`: nodes, edges, packets, states | node ids | — | `components/specs/SystemCanvas.md` |
| **CodeMorph** | coding, interview, before → after code | `CodeMorphData`: versions, focus, notes, terminal | `code`, `terminal`, `ref:<name>` | `--code`; `tools/worlds/highlight_code.mjs` | `components/specs/CodeMorph.md` |
| **DataStructureCanvas** | DSA | `DsData`: structures, steps; `code` pane | structure ids, `code` | `--code`; same highlighter | `components/specs/DataStructureCanvas.md` |
| **StageStack** | an app moment and what happens behind it (the default FULL pattern for an app-moment hook) | `phone`, back-stage `SystemData`, `payoff` | `all`, `front`, `back`, `payoff`, node ids | — | `components/specs/StageStack.md` |
| **SequenceWorld** | OIDC, OAuth, webhooks, payments | `SequenceData`: actors, messages, zooms | actor ids, message ids (camera follows by default) | — | `components/specs/SequenceWorld.md` |
| **ArticleWall** | news, commentary | `ArticleData`: pages, marks, quotes | page ids, mark ids | `tools/worlds/capture_article.mjs` | `components/specs/ArticleWall.md` |
| **MapWorld** | location, distance | camera keys in lng/lat, GeoJSON layers | `camera()` keys (not shots) | `--maps` | `components/specs/MapWorld.md` |

**All but MapWorld** take `shots` (what to look at), `layout` (FULL / SPLIT over time; MapWorld: use `MapSplit`) and `overview` (the whole world: the thumbnail or carousel still, taken on the final frame).

**Hosts:** existing components sit inside a world: a SystemCanvas node's `content` (e.g. `CircuitBreakerMCB`, `QueueShield`, `ProviderNode`, `RetryStorm`), CodeMorph's terminal (`TerminalCard`), SequenceWorld's close-up (`CodeCard`, or any component in `render`), ArticleWall's chips (`SourceChip`), any world's `hud` (including `EvidenceCard`, the evidence flash).

**HEAD beats** between acts: keep the world mounted and cover it with the head, so it resumes where it was.
