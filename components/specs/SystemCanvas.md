---
code: components/code/worlds/SystemCanvas/SystemCanvas.tsx
props: "data (SystemData), shots, layout, frames, overview, hud; bg (WorldStage); LayoutKey cut"
preview: components/code/worlds/SystemCanvas/preview.png
variants: "hosted nodes (content), queues, counters, records, latency timers, node opacity, backdrop node"
last_used: system-design-of-ai/data-01-vector-database-18
---
# SystemCanvas

**Purpose:** one architecture as a world: it builds up act by act and the camera visits whatever is being talked about. Base: `components/specs/WorldBase.md`. Data types: `components/code/worlds/SystemCanvas/types.ts`.

## Data
- **Nodes** `{id, x, y, w?, h?, label, sub?, logo | glyph, at?, counters?, queue?, content?}`. Official logo whenever one exists (`glyph` only for things without one: user, server, db, queue, browser). `at` = the cue frame it joins. Default 340x170 world px; canvas about 1100 wide reads well at 9:16.
- **Edges** `{id, from, to, at?, drawFrames?, sides?, bend?, label?, labelDx?, labelDy?, dashed?}`: draw on with `draw()`, the arrow head riding the tip.
- **Packets** `{edge, at, reverse?, latencyMs?, dur?, label?, tone?}`: speed shows latency. The label parks mid-wire until the wire's next packet (≥ 24 frames).
- **States** `{target (node or edge id), state, at, until?, label?}`: the badge text is `label` ("HIT · 1 ms", "STALE"). only failure jolts the node. Edges recolour over time with keys on the edge id (idle → `active` → `failure` → `hit`; latest `at` wins, `until` ends a key); the switch is a cut on the word, not a fade.
- **Counters** `{prefix, suffix, decimals, label, keys: [{at, value, dur?}]}`: ₹ cost, req/s; Indian digit grouping. Numbers must match the script and be sourced or marked illustrative.
- **Timers** `{edge, at, land, ms, until?, dx?, dy?}`: a latency counter under a wire's label, counting 0 → `ms` from `at` to `land`. **A miss** = the `miss` state, then a long `dur` packet to the source with a timer: the wait is what the viewer should feel.
- **Record** `{keys: [{at, text, tone?}]}`: the value a node holds ("user:7 → Sam"); it flashes when it changes. Empty text clears it. **Staleness needs its cause on screen:** the write reaches the source, its record changes, the cache's doesn't, and the reader gets the old value.
- **Queue** `{cap, keys}`: slots fill; with `overload` they turn accent2.
- **`content`** hosts an existing component as a node, drawn inside the node's w×h (`CircuitBreakerMCB`, `QueueShield`, `ProviderNode`, `RetryStorm`, …).

- **`opacity`** (0..1, default 1) on a node: fade a card the camera cuts off; its wires fade with it. **`backdrop`**: decoration behind the world; layout QA does not count it as content.

## Camera
`shots` focus node ids. Prefer wires that leave a clear gap for labels (`sides: ['bottom', 'top']` in portrait). Add nodes act by act; end on `overview`.

**Supersedes:** PipelineCanvas, HubSpoke, DiagramBlock, FlowArrow and FlowDiagram's node builder (their specs and code stay).
