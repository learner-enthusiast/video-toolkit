---
code: components/code/MapView/MapView.tsx
props: "windows [{at, box, dur?, cut?}], hud(win, card), filter + MapWorld props"
variants: "a MapWorld window of any box (hook card, phone screen, SPLIT card, FULL, half-frame)"
last_used: uber-live-location
---
# MapView (LayoutKey.view): a map window of any box

**Why:** `MapSplit` only knows FULL and the ReelSplit card. B02 needs the map inside a phone screen; B01 inside the hook card's lower part; B08 inside the bottom half of a Compare. One full-size map, never resized, seen through a window.
**Props:** `MapWorld` props (minus attribution) + `windows: {at, box, radius?, dur?, cut?}[]`. Old `layout` keys keep working: `windowsFromLayout(layout)` maps FULL / SPLIT to their `view` boxes.
**Look:** window = clip + one radius, 2 px border and shadow that fade in with "how far from full frame" (a full-frame window has none). The point at the map's centre stays at the window's centre: the camera decides what the window shows. Attribution "© OpenStreetMap contributors · © OpenMapTiles" is drawn inside the window's top-right corner (visible on every map scene).
**Motion:** box morph by `dur` frames (default 14, REFRAME), ease-in-out, or `cut` for a logged hard cut. Never linear.
**Children:** `overlay(at, cam)` as MapWorld (same camera maths); `hud` children are drawn in window-local px above the map, clipped.
**Hindi twin:** same props (data in, no text).
