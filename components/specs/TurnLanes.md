---
code: components/code/TurnLanes/TurnLanes.tsx
preview: components/code/TurnLanes/preview.png
props: "scenes[], chips?, snapAt?, failAt?, hidden?, wave?"
variants: "default, wave (draft)"
last_used: system-design-of-ai/13-voice-ai-latency
---
# TurnLanes

**Purpose:** Two-speaker conversation panel: who talks when, with a measuring bracket for the gap between turns.

**Use:** Voice or chat turn-taking: gaps, overlaps, silence detection, interruptions. 960x560.

**Motion:** Each scene rewinds the last with a 10-frame sweep; bars grow, the bracket counts, pills pop.

**Wave variant (draft):** `wave` (true or `{seed?, settle?}`) draws each speaking span as a seeded waveform instead of a bar: caller = accent, agent = ink (accent2 equals accent in brand 1), silence = flat dashed grey line. Overlap = both lanes live at once; streaming = give the lower block a `grow` that starts before the upper one ends. Waves wiggle while growing, then fade to a held shape over `settle` frames (default 24). Block labels are not drawn in wave mode. Preview: `preview-wave.png` (`Preview-TurnLanesWave`). Without `wave`, output is pixel-identical to before.

**Gotchas**

- Brand: no red/green; bad = dim grey + warning mark, good = accent (`brand.md`).
- All frames come in as data from spoken-word cues, never fixed times.

## Code

Saved: `components/code/TurnLanes/TurnLanes.tsx` (preview: `preview.png`). Import it, set props; extend with a new prop rather than copying. Brand values come from `components/code/theme.ts`.
