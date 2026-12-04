---
code: components/code/PhoneBezel/PhoneBezel.tsx
props: "screen (Box), at, out, slide, dim"
variants: "see-through phone body around a MapView window"
last_used: uber-live-location
---
# PhoneBezel (PhoneMockup: see-through screen)

**Why:** the phone's screen is a window onto the real map (B02). `PhoneMockup` paints its own screen; this draws only the body around a screen rect, so the `MapView` window shows through.
**Props:** `screen` (Box: the see-through rect, frame px), `at`, `out?`, `slide?` (0 = in place … 1 = slid off the bottom), `dim?` (0..1, bezel dims for the freeze), `notch?`.
**Look:** body = brand `inkFill` with 2·s px `phoneEdge` edge, radius 54·s outside / 42·s inside (s = screen.w / 440), notch pill; shadow from the theme; no fill inside the screen rect (a cut-out via box-shadow ring, so nothing covers the window).
**Motion:** springs in on `at` (scale 0.96 → 1, fade); `slide` is driven by the caller (the pull-out: bezel slides down and off while the window grows to FULL), `dim` eases to 0.5 on the freeze.
**Gotchas:** draw it above the map window and below captions; the window radius must equal the inner radius so no corner of the map pokes out.
