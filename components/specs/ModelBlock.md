# ModelBlock

**Purpose:** one glowing block that stands for an AI model ("1.1T"). The same object runs the whole video: hook, node in a map, recap card.

**Props:** `value` (big text, e.g. `1.1T`), `label` (name under it), `sub` (small line), `logo` (staticFile path, small, top-left), `size` (px width), `glow` (0..1), `x`,`y` (centre), `at`, `out`, `morph` (0..1 → a razor, see RazorBlades).

**Look:** brand surface card, 2 px border, brand radius, accent glow ring (box-shadow in accent at 25% alpha, breathes ±8%). `value` Inter 900, accent colour; `label` Inter 800 text colour.

**Motion:** enters with a spring scale 0.9 → 1; glow breathes on a slow sine (ease-in-out, never linear). Exits with `out` (scale to 0.9 and fade).

**Gotchas:** logos keep official colours (`object-fit: contain`); no emojis; value never wraps.

**Added for amazon-ergo (2026-12-06).**
