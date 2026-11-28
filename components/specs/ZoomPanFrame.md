---
code: components/code/vendor/remotion-ui/ZoomPanFrame.tsx
props: "src, imgW, imgH, w, h, stops [{at, x, y, scale, dur}], children"
variants: "none"
last_used: nearest-drivers
---
# ZoomPanFrame

**Purpose:** a camera move across a still (an article screenshot): start on the page, push to the line being quoted, travel to the next one. Replaces a static screenshot or a plain Ken Burns.

**Motion:** focal stops on cue frames, through `camera()` (ease-in-out or spring, geometric zoom). The still never shows past its edges. `children` draws highlights in image pixels, so they ride with the camera.

**Rules:** never alter the page content. Zoom until the quoted line is readable (≥ 28 px on screen). Don't upscale past ~1.6x the capture's pixels: capture at device scale 3.
