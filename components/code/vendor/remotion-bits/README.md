# Vendored: remotion-bits (Scene3D camera system)

- **Source:** https://github.com/av/remotion-bits @ `de35fda` (npm `remotion-bits` 0.2.1), 2026-11-28.
- **License:** MIT, as declared in `package.json`, the README and npm. Upstream ships **no LICENSE file**, so there is no license text to copy.
- **Needs:** `three` (MIT) for the camera matrices; the scaffold adds it.
- **Spec:** `components/specs/Scene3DWorld.md`.

**Copied:** `Scene3D`, `Step`, `Element3D`, `context`, `types` (from `src/components/Scene3D/`) and the utilities they import
(`motion`, `interpolate`, `interpolate3d`, `transform3d`, `color`, `random`, `StepContext`). Not copied: `StepResponsive` and every other bit.

**Local changes**
- `Scene3DWorld.tsx` and `index.ts` are ours: camera stops on word-cue frames instead of fixed step durations.
- No easing given now means `easeInOutCubic` (upstream: linear), in `utils/motion.ts`.
- `utils/color.ts` blends with Remotion's `interpolateColors` instead of `culori` (one dependency less).
- `types.ts` declares `StaggerDirection` itself; import paths point at `utils/`.
- No theme colours were in these files. Anything drawn inside the world takes its colours from `components/code/theme.ts`.
