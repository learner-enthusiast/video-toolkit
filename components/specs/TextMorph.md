---
code: components/code/TextMorph/TextMorph.tsx
props: "from, to, mode (strike | shuffle | scramble), at, dur, out, size, w, highlight, dark, align"
variants: "strike: old text struck, new text lands · shuffle: shared letters hop to their new slots · scramble: characters cycle like a terminal, then settle left to right"
last_used: —
---
# TextMorph

**Purpose:** a phrase turns into another on screen, so the change itself is the point ("Web Developer" → "Software Engineer"; a headline updating; personal data turning into masked tokens). Scramble seen in `motion-refs/cards/4cf61a8f.md` and `aae30f93.md` (text morphing in place).

**Props:** `from`, `to`, `mode` (`strike` | `shuffle` | `scramble`), `at` (cue frame), `dur`, `out`, `size` (px, default 64), `w` (box width, the text centres in it; default: its own width), `highlight` (words of `to` put on an `accent` block), `dark` (punch look: `punchBg` / `onPunch`), `align` (`center` | `left`).

**Look** (theme tokens only)
- **Strike:** `from` in `textDim`, Inter 800; an `accent` line (rounded, tilt -1°) draws through it, centred at baseline − 0.33·size; `to` lands 0.25·size below it in the brand headline font, `accent`, larger.
- **Shuffle:** uppercase Inter 900, +0.06em tracking. Letter x positions come from measured glyph advances (`layout/measure.ts`, kerning included), so every shared letter lands exactly where it sits in `to`. Hop arc 0.6·size: right-movers arc up, left-movers arc down (spring, 2-frame stagger); the others fade out or pop in.
- **Scramble:** monospace, laid out at max(len(`from`), len(`to`)) so settled characters never shift. The unchanged prefix is never scrambled. Characters cycle through glyphs, then settle left to right. Settled = `text` (`onPunch` when dark); cycling = `accent`.
- **Highlight:** ONE rounded block (radius `R`) per highlighted word of `to` (`accent2` fill, `onAccent` text; the highlight-block token, so Brand 4 gets #E0182D), in all three modes; in shuffle/scramble it pops in once the word has settled.

**Motion**
- Starts on the spoken trigger word. Defaults: strike 20 frames, shuffle 24, scramble `6 + 1 frame per character`. Spring or ease-in-out; the glyph cycling changes every 2 frames and stops when it settles (no idle motion).
- The finished phrase holds, then fades over 8 frames ending at `out`.

**Gotchas**
- Shuffle needs ≥ 70% shared letters to read as a reshuffle ("WEB" → "SOFTWARE" shares few): swap that word as a strike, and let the shared words stay put.
- Scramble on a long sentence is slow: keep it to ≤ 28 characters, or scramble only the part that changes (two TextMorphs side by side).
- Keep the text inside the safe margin; never cover the face in HEAD.
- Scramble is centred at the longer length: when `to` is shorter it sits about half a character left of centre per missing character (≈ half the length difference).
