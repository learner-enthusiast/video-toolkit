# Vendored: RemotionUI (ZoomPanFrame)

- **Source:** https://github.com/riaz37/remotion-ui (remotionui.com) @ `5d70320`, `apps/web/registry/bases/default/scenes/zoom-pan-frame`, 2026-11-28.
- **License:** MIT (`LICENSE`).
- **Spec:** `components/specs/ZoomPanFrame.md`.

**Local changes**
- Takes any number of focal stops on cue frames (upstream: one move over the whole composition), through our `camera()` (geometric zoom, ease-in-out or spring).
- The still never shows past its own edges. It sits in a rect (`w`, `h`) with the theme's surface, border, radius and shadow.
- Removed: the vignette, the label chip, video sources (use `OffthreadVideo`), RemotionUI's theme, safe-area and easing helpers, and its Inter font load.
- `children` draws highlights in image pixels, so they ride with the camera.
