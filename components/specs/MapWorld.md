---
code: components/code/MapWorld/MapWorld.tsx
props: "w, h, cameraKeys, layers, overlay, tilesUrl, attributionCorner"
preview: components/code/MapWorld/preview.png
variants: "none"
last_used: uber-surge-pricing
---
# MapWorld

**Purpose:** a real map as one persistent world for a WORLD act (`layout-states.md`): the camera moves between beats, and overlays are drawn on real streets.

**Needs:** the `--maps` scaffold flag (`maplibre-gl`, `@turf/turf`, `h3-js`). Built on the MapLibre technique in the `remotion-maps` skill.

## Tiles and style
- **OpenFreeMap** public instance (https://openfreemap.org): free, no API key, no request limit. OpenStreetMap data in the OpenMapTiles schema, via `https://tiles.openfreemap.org/planet` (TileJSON; the tile build changes weekly, so a re-render weeks later can differ in small details).
- The style is built in code (`mapStyle.ts`) from theme tokens: background, parks, water, buildings, roads, rail. No label, sprite, glyph or **boundary** layers. Place names are HTML labels in brand fonts (`overlay`).
- **Attribution (required):** "© OpenStreetMap contributors · © OpenMapTiles", small, in one corner (`attributionCorner`). Keep it clear of the caption band and of the right 15% / bottom 20% of a 9:16 frame where possible.

## Motion
- `cameraKeys` are `camera()` keys (`anim.ts`): x = longitude, y = latitude, zoom = map zoom level, `at` = cue frame. The map gets `jumpTo` on every frame. Never `flyTo`, `easeTo` or a map transition (`fadeDuration: 0`, style `transition` 0).
- Overlays are `layers` computed for the current frame: driver dots (`circle`), a Turf circle (`fill` + `line`), H3 cells from `h3-js` (`gridDisk`, `cellToParent`, `cellToBoundary(h, true)`), an S2 grid (GeoJSON made by a prep script, never typed), routes (`turf.lineSliceAlong` with `draw(...).progress`). Colours from `theme.ts`.
- `centerFor(lngLat, zoom, sx, sy, w, h)` (`mercator.ts`) turns "this place at this spot on screen" into a camera key.
- A window onto the map (a SPLIT card) clips and shifts one full-size map: never resize it. **`MapSplit`** (`MapSplit.tsx`) does this: `MapWorld`'s props plus `layout` (FULL / SPLIT keys), the frame's centre staying at the window's centre, the attribution inside the window. Hand-rolled windows: pass `attribution={false}` and draw `ATTRIBUTION` inside.
- `overlay(at, cam)` places HTML (pins, tags, typed IDs) with the same camera maths (`mercator.ts`), so labels never lag the tiles.

## Rules
- Render with ANGLE on the NVIDIA card through `gpu-run`: `tools/jobs/gl_env.sh` sets `--gl="$REMOTION_GL"` (`angle-egl` pinned to NVIDIA; `angle` where that file is absent). Never wrap it in `FastMove`, `Transit` or a layout that remounts it: one instance stays mounted for the whole act.
- A tile, style or source error, or a basemap with no features, **cancels the render**. A tile that never arrives times the frame out; the frame is retried twice, then the render fails. It never renders a blank map.
- Check a short MP4 for shimmer on fine street detail while the camera moves (a live per-frame camera can shimmer in headless WebGL). If it does, hold the camera stiller over dense detail, or move to the fixed-plate method in the `remotion-maps` render-stability note.
- **Road routes:** fetch once in Prep or Compose, cache as GeoJSON in the project's `work/`, never fetch during a render. OSRM's public demo server (`router.project-osrm.org`, OSM data, light use only) works. If no free router works, trace the route along real streets by hand. Either way label it "example".
- Never draw an India outline from a source without India's official boundary.
