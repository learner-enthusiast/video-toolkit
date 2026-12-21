# Brand 4 (Crimson, red-room hook)

Theme: `components/code/themes/brand4.ts`. Shared rules: `brand.md`. One brand, two moods: **Crimson** for every normal beat, **red room** for the hook and punches.

**Colors**
- Page `bg #110A0B`, card `surface #1B1113`, `border #3A2225`, grid `#2A1719`. Text `#F7EDEC`, dim `textDim #8E7A7B`.
- Red `accent #FF3341`: lines, icons, key text, focus. Highlight blocks `accent2 #E0182D` with cream `#FFF6F0`. Small text never sits on `accent` (3.4:1, large bold type only).
- Red room: page `punchBg #C8102E`, panels `darkPanel #8E0B20`, text `onPunch #FFF6F0`, dim `dimOnPunch #F6C9CE`.
- Red is the accent, so it never means good. Bad = dim + red warning mark; good = bright cream, bold, with a check (`good` token). No green anywhere.

**Background**
- Crimson page with a soft 28 px dot grid (`gridBg()`).
- Red room only for the hook (first 4–5 s) and punch moments: each ≤ 2 s, at most ~3 per reel, never a dense beat.

**Cards**
- Surface fill, 2 px border, 14 px radius, one shadow `0 10px 28px rgba(0,0,0,.5)`. Focused card: 2 px accent border and a soft red glow.

**Type**
- Headlines: Inter 800 on Crimson, 900 in the red room; the key word in red (in the hook: on the red block).
- Kicker: JetBrains Mono caps with a leading dash, red on Crimson, `dimOnPunch` in the red room.
- Big numbers: JetBrains Mono with an accent → `gradientEnd #FF8A5C` gradient. Code and labels: JetBrains Mono.

**Hook** (`hookStyle: 'redroom'`, `pipeline/hook.md`)
- `HookPage` paints the red room, then springs to Crimson at the hook's end (`cut` when the first beat is HEAD).
- Headline: cream box, no border or shadow, wine `#2A0A10` Inter 900; the accent phrase on a `#C8102E` block (6 px pad, radius 5), never split. The hook visual uses `darkPanel` panels with cream text.

**Captions**
- Use the default 1.2× spring in `pipeline/subtitles.md`. Set brand overrides in `captionPop`.
- White Inter Black in a dark translucent pill. CAPS emphasis uses cream on an `accent2` block. Red signals attention, never success. The pill stays dark in red-room punches. One or two words at a time.
- Placement, safe zone and hook hiding as in `brand-3.md`.

**Logos:** always on the white `logoTile`, in both moods.

**Thumbnail:** red-room page, cream headline box, the accent phrase on the red block. **Carousel:** cover slide in the red room, the rest Crimson.

**3D:** dark materials, light edges, red highlight on the focused object; soft even lighting.

**Signature components:** none yet; shared components only.
