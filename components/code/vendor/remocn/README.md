# Vendored: remocn (transitions and a text reveal)

- **Source:** https://github.com/Remocn/remocn @ `f6aee74`, fetched with `npx shadcn@latest add @remocn/<name>` in a scratch directory, 2026-11-28.
- **License:** MIT (`LICENSE`).
- **Needs:** `@remotion/transitions` (Remotion License, like `remotion` itself); the scaffold adds it.

| File | Registry name | Spec |
|---|---|---|
| `whipPan.tsx` | `whip-pan` | `components/specs/WhipPan.md` |
| `pushThrough.tsx` | `push-through` | `components/specs/PushThrough.md` |
| `venetianBlinds.tsx` | `venetian-blinds` | `components/specs/VenetianBlinds.md` |
| `MaskRevealUp.tsx` | `mask-reveal-up` | `components/specs/MaskRevealUp.md` |
| `Transit.tsx` | ours | `components/specs/Transit.md` |

**Local changes**
- All: `"use client"` removed. remocn's `useGlide` helper (a DOM patch that nudges text off the pixel grid) is dropped, and `useSceneFrame`/`useSceneConfig` became Remotion's hooks (our videos are 30 fps).
- `pushThrough`: new `origin` prop (the point the camera dives into); opacity and blur ramps are ease-in-out (upstream had linear ones); no empty `blur(0px)` filter.
- `venetianBlinds`: the shade colour comes from the theme (`T.text`), not black.
- `MaskRevealUp`: rewritten around cue frames (`at`, `out`) with our theme's headline font and colour; upstream's timeline engine is not copied.
- Left out on purpose: glitch, light-leak, glow and shader pieces (not brand 1), and `shape-cut` (tied to remocn's own headlines, fonts and logo).
