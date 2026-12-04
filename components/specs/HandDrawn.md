---
code: "downloaded: components/code/vendor/agent-shuriken/InkPrimitives.tsx (skills-remote.json)"
props: "InkPath: d, progress, delay, color, width, fill, opacity · handDrawProgress(progress, delay)"
last_used: —
---
# HandDrawn

**Purpose:** lines that draw themselves like ink, for a quick sketch of a story or an analogy: a house, an arrow, a circle round a word, a thought cloud, a ground line. Sits next to a StickFigure.

**Don't use it** for dense flows, architecture, data or code: those stay on SystemCanvas / FlowDiagram. No sketch with more than about 8 strokes, and no box-and-arrow chain.

**Import** (inside `<svg>`): `import {InkPath, handDrawProgress} from '../shared/vendor/agent-shuriken/InkPrimitives';` Missing file: `vt-python tools/fetch_remote_skills.py`.

## What we use
- `InkPath`: one stroke. `d` (SVG path), `progress` 0..1 of the whole drawing, `delay` 0..1 = where this stroke starts in it, `color`, `width`, `fill` (fades in with the stroke), `opacity`. Round caps and joins are built in.
- `handDrawProgress(progress, delay)`: the same 0..1 per stroke, to bring a label or icon in with its stroke.
- **Not `InkDoublePath`:** its under-line colour is hard-coded. For a line crossing others, stack two `InkPath`s with the same `d` and `delay`: page colour at `width + 6`, then ink.

```tsx
const p = ease(f, at, at + 36); // ../shared/anim: ease-in-out, from the word cue
<svg width={w} height={h} style={{overflow: 'visible'}}>
  <InkPath d={roof} progress={p} color={C.text} width={8} />
  <InkPath d={ring} progress={p} delay={0.6} color={C.accent} width={8} />
</svg>
```

## Colour (theme.ts only; always pass `color`, the default is off-brand)
| Scene | Ink | One highlight stroke | Under-line / fill |
|---|---|---|---|
| page (`C.bg`) | `C.text` | `C.accent` | `C.bg` / `C.surface` |
| punch (`C.punchBg`) | `C.onPunch` | `C.accent2OnPunch` | `C.punchBg` / `C.darkPanel` |

Faint guides: `C.line`. Never a hex value.

## Rules
- Stroke 6–10 px at 1080 wide (never under 5); one stroke weight per sketch, matching the figure beside it.
- Whole drawing 0.8–1.5 s, strokes staggered by `delay` steps of 0.1–0.2, starting on the spoken word. Never linear.
- Once drawn, keep it alive (slow camera push or a small bob) and give it an exit (fade, or run `progress` back).
- Paths are written for the component's rect (props in, no hard-coded canvas x/y); stay inside the safe area, clear of captions and my face.
- One short scratch SFX on the first stroke only (`pipeline/sound.md`).
