---
code: components/code/HandMark/HandMark.tsx
props: "kind (circle | underline | strike | bracket | box | cross), w, h, at, dur, out, tone (accent | ink | alert), width, seed"
variants: "circle round a word or number · wavy underline · strike-through · [ ] brackets · rough box · cross-out"
last_used: —
---
# HandMark

**Purpose:** a quick marker mark drawn onto the object being talked about: circle the number, bracket the rows, strike the wrong line. Seen in `motion-refs/cards/f24024c6.md` (hand-drawn circles, brackets and strike-throughs landing on objects).

- Place it over the target's rect: `w`×`h` is the target (the word, the row, the card); the mark draws around or across it and overflows a little, like a real pen.
- **`kind`:**
  - `circle`: one wobbly loop that overshoots its start, like a pen circling.
  - `underline`: a slightly wavy line under the rect.
  - `strike`: a line through the middle, tilted ~2°.
  - `bracket`: `[` then `]` on each side, drawn one after another.
  - `box`: a rough rectangle that doesn't quite close.
  - `cross`: two strokes, top-left → bottom-right, then top-right → bottom-left.
- **Motion:** draws on over `dur` frames (default 16; circle 20), ease-in-out, from the cue word in `at`. Multi-stroke kinds split `dur` between their strokes. Exit fades over 8 frames ending at `out`.
- **Colour:** `tone` picks a theme token: `accent` (default), `ink` (`text`), `alert` (a failure). `width` is the stroke (default 7).
- `seed` changes the wobble so two marks on one board don't look identical.
- **Rules:** it marks an object that is on screen; it never stands alone. One mark per spoken point; it gets one SFX (a marker squeak) on its draw. Built on `InkPath` (`HandDrawn`, vendored).
