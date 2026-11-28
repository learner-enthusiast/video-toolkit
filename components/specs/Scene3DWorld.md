---
code: components/code/vendor/remotion-bits/Scene3DWorld.tsx
props: "stops [{id, at, x, y, z, rotateX, rotateY, rotateZ, scale, content}], moveFrames, perspective"
variants: "none"
last_used: none
---
# Scene3DWorld

**Purpose:** one persistent 3D world with a camera that flies from stop to stop on cue frames. Use it when depth explains something (layers, a stack, a zoom from system to part); a flat world uses `camera()` or `MapWorld`.

**From:** remotion-bits `Scene3D`, `Step`, `Element3D`, `useCamera` (`components/code/vendor/remotion-bits/README.md`). Needs `three`.

**Motion:** every flight is ease-in-out over `moveFrames`, starting at the stop's `at`. Scenery goes in `Element3D` children. Keep rotations small (≤ 12°) so text stays readable.

**Use:** `import {Scene3DWorld, Element3D} from '../shared/vendor/remotion-bits';`
