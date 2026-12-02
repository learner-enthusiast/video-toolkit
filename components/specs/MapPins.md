---
code: components/code/MapPins/MapPins.tsx
props: "CarGlyph{heading,size,color,ring}, RiderPin{pulse}, Dot{ring}, WorkerChip{id,state}, RingTimer{at,secs,size}"
variants: "map overlay glyphs"
last_used: uber-live-location
---
# MapPins

**Purpose:** the small glyphs a MapWorld act draws over real streets: a generic top-down car (never a brand's artwork), the rider pin, a ping dot with an expanding ring, a worker chip (W1–W6, states idle / hit / asked / dim / failure) and a looping `RingTimer` ("every 4 s").
**Look:** tokens from the theme only; bad = dim + amber mark, good = green. **Used in:** `uber-live-location` (hook, B02–B05, B08, B12–B16, B19).
