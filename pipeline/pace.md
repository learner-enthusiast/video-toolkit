# Pace rule (Cut stage)

Every final is **≥ 160 wpm**, never slowed, never sped above the cap (default **1.3x**). The speed `k` is maths (`tools/cut/pace.py`), not a judgment call. It is decided once, in the Cut stage; Compose and Deliver never change it.

**wpm** = spoken words ÷ the cut's length at 1x, end card excluded, pauses included. A word is a token with a letter or digit. English: the spoken lines of `script.md` (`--script`, marks removed). Hindi: the romanized cut transcript (`--transcript transcript/hi/cut_roman.txt`); the twin gets its **own** `k`, never the English one.

**k** = `min(cap, max(1, k_floor, k_length))`, each rounded **up** to 0.01:
- `k_floor = 160 ÷ wpm_1x`
- `k_length = cut_1x ÷ (limit − end card)` (limit 179 s, end card 2 s; `--limit none` for long-form)
- If 160 wpm or the limit needs more than the cap: stay at the cap. `capped: true` goes in the handoff. `action: cut_lines` (still over 2:59) means Length step 4 (`pipeline/take-selection.md`).

**Run** (from `work/`): `render_cut.py 1` (writes `holds.json`) → `vt-python tools/cut/pace.py --script ../script.md --edl edl.json` → `render_cut.py <k>` → rough cut → gate.

**Check** a rendered video: `pace.py --check ../out/roughcut_preview.mp4 --script ../script.md --holds holds.json` (a file named `roughcut*` has no end card; any other file has one at its end). Exit 2 = under 160 wpm and not held at the cap, or over the limit. Rough-cut gate and final QA both run it; the handoff gives `wpm_1x → wpm_final` and `k`.
