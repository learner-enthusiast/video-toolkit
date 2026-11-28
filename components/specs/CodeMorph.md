---
code: components/code/worlds/CodeMorph/CodeMorph.tsx
props: "data (CodeMorphData), shots, layout, frames, overview, hud"
preview: components/code/worlds/CodeMorph/preview.png
variants: "CodePane alone (mini code, current-line bar)"
last_used: world-kits-demo
---
# CodeMorph

**Purpose:** code as a world: one editor card that morphs between versions. Built on **Code Hike** (`codehike` 1.1.0, MIT; scaffold `--code`) and our own Remotion code. Base: `components/specs/WorldBase.md`.

*Not copied:* `remotion-dev/template-code-hike` ships no license (`UNLICENSED`), so none of its code is used.

## Prep: highlight once
Write each version to a file, mark the lines the video points at with Code Hike annotations (`// !ref(1:3) name`, counted from the next line; the comment is removed), list them in a manifest, then from `work/remotion/`:
`node <toolkit>/tools/worlds/highlight_code.mjs code/<manifest>.json src/data/<name>.code.json`
Output is plain data (tokens with a syntax **role**, and `refs`). Colours come from the active brand per role, never from a code theme. No network at render time.

## Data
`{code, versions: [{id, at, dur?}], focus?: [{ref | lines, at, until?}], notes?: [{ref | lines, at, until?, text}], current?: [{ref | lines, at}], title?, logo?, tag?, width?, size?, terminal?}`
- **Morph:** tokens matched with Code Hike's `diffList`; removed ones fade first, kept ones slide, new ones fade in staggered. Token positions come from the monospace grid, not the DOM.
- **Focus** dims the other lines to grey. **Notes** open their own gap under the line, so they never cover code. **`current`** is a sliding bar.
- **`terminal`** reuses `TerminalCard` under the code.

## Rules
- JetBrains Mono ≥ 28 px on a 972 px card (size 30 default; under 28 throws). A line that doesn't fit throws: wrap it and drop trailing comments.
- Code uses the full 5%-margin width (`CODE_FRAMES`); the camera pans, and never zooms code below 28 px.
- On-screen code is the script's code: never change it to fit a morph.
