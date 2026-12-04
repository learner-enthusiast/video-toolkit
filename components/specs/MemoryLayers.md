---
code: components/code/MemoryLayers/MemoryLayers.tsx
preview: components/code/MemoryLayers/preview.png
props: "NoteCard: label, value, state, bright, w, h, size, style · LayerStack: layers, at, pagesAt, lit, ghostAt, lowOpacity · layerRects(names)"
variants: "note states plain / wrong / fixed · layer art none / lines / pages"
last_used: system-design-of-ai/14-agent-memory
---
# MemoryLayers

**Purpose:** a store as stacked planes (raw at the bottom, a thin outlined layer on top) and the facts in it as note cards that can be wrong and get fixed.

- `NoteCard`: `wrong` = struck through + warning mark; `fixed` = `good` fill + check. `bright` keeps a wrong value readable on a small preview.
- `LayerStack`: draws in a 900 x 850 box with `layerRects([...4 names, bottom first])`; set `art: 'lines'` or `art: 'pages'` + `pages` on a layer. `at[i]` per layer, from word cues. `ghostAt` shows dashed placeholders first.
- Cards that travel between beats are placed by the caller, so one card keeps one identity.
