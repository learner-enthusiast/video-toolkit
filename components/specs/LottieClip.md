---
code: spec-only (@remotion/lottie, scaffold flag --lottie)
props: "file, rect, at, playbackRate"
last_used: —
---
# LottieClip

**Purpose:** a tiny ready-made animation for an icon, an accent or a reaction (tick pop, confetti, loading dots). Never a diagram, a scene, a background or the thing being explained.

## File rules
- Free files whose licence **allows commercial use** only. Unclear, editorial-only or non-commercial: don't use it. No brand logos (those follow `CLAUDE.md` → Icons).
- Save in the project's `assets/lottie/` and add a row to `assets/lottie/SOURCES.md`: file, URL, author, licence, date.
- This is the one thing Claude may add under `assets/`: new Lottie files and their rows. Never change or delete what's there.
- Render from a copy in `work/remotion/public/lottie/`. Reject files that need external images, fonts or expressions.

## Brand colour
Recolour the **copy**: every fill and stroke colour in the JSON (`"ty": "fl"` / `"st"` → `c.k`, RGB 0..1, also keyframed values and gradients) maps to a `theme.ts` token of the active brand. No upstream colour survives.

## Code
Scaffold with `--lottie` (existing project: add `@remotion/lottie` at the project's Remotion version plus `lottie-web`).
```tsx
import {Lottie, type LottieAnimationData} from '@remotion/lottie';
const [data, setData] = useState<LottieAnimationData | null>(null);
const [handle] = useState(() => delayRender('lottie'));
useEffect(() => {
  fetch(staticFile('lottie/tick.json')).then((r) => r.json())
    .then((d) => { setData(d); continueRender(handle); }).catch(cancelRender);
}, [handle]);
// inside <Sequence from={at} durationInFrames={n} layout="none">
return data && <Lottie animationData={data} loop={false} style={{width: w, height: h}} />;
```

## Rules
- Each clip is **≤ 2 s** on screen (`n` ≤ 60 frames); trim with `n` or raise `playbackRate`. No loop to fill time.
- Starts on the spoken word, and exits (the wrapper fades or scales out).
- One per beat, small (≤ 320 px), inside the safe area, never over my face or the captions.
- Linear playback inside the file is fine; the wrapper's own motion is spring or ease-in-out.
- A visible hit gets one SFX from the kit (`pipeline/sound.md`).
