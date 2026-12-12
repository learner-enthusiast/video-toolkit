---
code: components/code/HexScramble/HexScramble.tsx
props: "text, at, to, dur, back, size, color, style"
variants: "encrypt · decrypt (back)"
last_used: whatsapp-e2ee
---
# HexScramble

**Purpose:** a readable message turns into ciphertext (or back), one character at a time, to show encryption.

**Look:** mono, one line, no ligatures. Each character runs through random hex digits before it lands, left to right.

**Motion:** ease-in-out over `dur` frames from `at`; `back` runs hex to text.

**Also exports:** `scramble(text, t, f, to)` for text inside another component.
