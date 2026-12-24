---
code: components/code/ProgressMascot/ProgressMascot.tsx
preview: components/code/ProgressMascot/preview.png
props: "width, bottom, finaleSec; withMascot(Video)"
variants: "one look; shell in the brand accent"
last_used: —
---
# ProgressMascot

**Purpose:** a progress bar as a joke: a snail with a rocket on its back crawls along the bottom edge. On by default for reels.

**Look:** `icons/ui/snail-rocket.svg`, 130 px wide (about 81 px tall), 10 px above the bottom edge. The shell and the rocket trim take the active brand's accent; the other colours are the file's.

**Position:** `x = frame / durationInFrames × (1080 − 130)`: left edge at the first frame, right edge at the last. The duration is the composition's own, so it is the final length after cuts and speed-up. This is the one linear motion in a video, on purpose.

**Motion:** every 0.8 s a hop of up to 6 px and a ±2.5° lean. The flame changes length and height every 2 frames (seeded, so renders repeat). Over the last 2 s the flame grows to about 2.4×; the snail keeps the same speed.

**Layers:** above everything, end card and wipes included.

**Captions:** reel captions end at y 1248 (`safeZone.ts`), far above the snail (top edge about y 1820). Nothing else readable goes below y 1800. The platform's own UI may cover the bottom edge in the app.

**Use:** wrap each 9:16 video composition (main, trailer), never a cover, still or carousel:

```tsx
const Video = withMascot(Main); // module level, never inside a component
<Composition id="Main" component={Video} … />
```

**Switch off:** `REMOTION_MASCOT=off` in `work/remotion/.env` (`scaffold_remotion.py --no-mascot` writes it). `**Mascot:** off` in the prompt or `script.md` asks for that.
