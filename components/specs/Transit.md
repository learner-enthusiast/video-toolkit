---
code: components/code/vendor/remocn/Transit.tsx
props: "at, dur, presentation, from, to, background"
variants: "none"
last_used: zoom-system-design/01-connect-100-people
---
# Transit

**Purpose:** plays one transition presentation at a cue frame between two cue-driven scenes (our videos are laid out by frames, not by `TransitionSeries`).

**Rules:** the scenes must be stateless DOM or SVG (they remount when the transition ends): never `OffthreadVideo` or `MapWorld`. Presentations: the vendored ones, or `slide` / `wipe` from `@remotion/transitions`. No fades (`pipeline/motion.md`).
