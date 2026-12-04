---
code: components/code/StickFigure/StickFigure.tsx
preview: components/code/StickFigure/preview.png
props: "StickSleeper: w, h, bubble, children, at, out, dark · StickFigure: x, y, pose, scale, facing, face, dark, seed, children(joints)"
variants: "sleeper with a thought bubble · posed figure"
last_used: system-design-of-ai/14-agent-memory
---
# StickFigure

**Purpose:** a person acting out an idea: sleeping / dreaming, confused, celebrating, pointing. One figure, one beat. Not for flows or data (SystemCanvas / FlowDiagram). First used in AI System Design #14's hook.

**Setup:** scaffold with `--stickman` (copies the engine to `src/stickman/`). Existing project: copy `.claude/skills/stickman-video/assets/engine/` there and drop `src/shared/StickFigure` from `tsconfig.json`'s `exclude`. Missing: `vt-python tools/fetch_remote_skills.py`. Never open the skill's docs or run its workflow.

## Our components (`../shared/StickFigure/StickFigure`)
- `StickSleeper`: in bed, breathing, rising Z's, moon, stars, thought cloud. `w` 900–960, `h` ≥ 520; the cloud overhangs `w` by about 22 px, so at x 65 use `w` ≤ 920. `children` fill the bubble (default rect `dreamBubble(w)`, 440 x 96). `dark` on a punch / red-room scene. `at`, `out`.
- `StickFigure`: inside your `<svg>`; `x, y` = hip. `face`: `eyes | closed | none`. Breathes by itself.

```tsx
<svg width={w} height={h} style={{overflow: 'visible'}}>
  <StickFigure x={300} y={ground - 92.5 * 2.2} scale={2.2} pose={P.cheer} dark={dark} />
</svg>
```

## Poses (`P`, from `../stickman/stick`; spread first: `{...P.shrug, head: 14}`)
| Acting | Pose | Add |
|---|---|---|
| confused | `{...P.shrug, head: 14}` or `P.think` | a "?" popping above `j.headC` |
| celebrating | `{...P.cheer, la1: -135, la2: -15, ra1: 135, ra2: 15}` (plain `cheer` crosses the head) | a hop: `y` up 40 px and back, ease-in-out |
| pointing | `P.pointR`; `facing={-1}` points left | the target beside the hand `j.rHand` |
| also | `stand crouch hold facepalm sit sad shock carry handshake` | |

## Engine calls we use
- `Pose` = `x, y` (hip), `lean` (>0 right), `head`, `rot` (whole body), arms `la1 la2 ra1 ra2`, legs `ll1 ll2 rl1 rl2`. Degrees: 0 down, 90 right, 180 up. Forearm / shin angles are relative to the upper limb.
- `STAND` default pose; `solve(pose, scale, facing)` → joints (`hip neck headC headR lHand rHand lFoot rFoot …`) without drawing, to aim a prop.
- `<Figure pose color scale facing face="none">{(j) => …}</Figure>`: static draw; `draw` 0..1 sketches it in.
- Acting over time: `poseAt(f, keys, base)` with `keys = [{f, p, e?}]`, then pass the result to `pose` as `{...result}` and `x, y` from it. Keys are cumulative; before the first key its pose holds (add `{f: 0, p: {}}` to start from the base).
- Extra life: `addPose(p, walkCycle(f))`, `runCycle(f, speed)`, `idle(f, seed)`. `groundY(scale, ground)` = hip y with feet on the ground.

## Pitfalls
- Always pass `e: SMOOTH` on keys (the default `SNAP` overshoots; use it only for a hit). Never a linear easing.
- Key frames come from word cues, never fixed times.
- Don't use the engine's `Actor` defaults, `face`, `accessory` or `label`: their colours and fonts are hard-coded. Don't use `fx.tsx`, `common.tsx` or `props.tsx`.
- A held object at hand height hides the head: hold it 75–110 px above the hands' midpoint.

## Brand colour (`theme.ts` only)
Page: figure `C.text`. Punch scene (`dark`): figure `C.onPunch`, fills `C.darkPanel`. One figure colour for the whole video; accent only for the thing it acts on.

## Size and safe zone
A standing figure is about 220 x `scale` px tall: use `scale` 1.8–2.6 at 1080 wide (never under 1.5). Keep head, hands, props and bubble inside `SAFE` (`../shared/safeZone`: x 65–1015, y 288–1248), clear of captions, and never over my face. Check a still at each pose key. It enters, keeps moving and exits; a visible hit gets one SFX (`pipeline/sound.md`).
