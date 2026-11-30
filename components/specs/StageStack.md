---
code: components/code/StageStack/StageStack.tsx
props: "phone {app, tagline?, screen, w?}, data (SystemData), payoff {label, note?, keys, prefix?, suffix?, decimals?, done?}, reply? {at, land, from, label, toY?}, shots?, layout?, keepOut?, hud?"
variants: "default"
last_used: full-layout-demo
---
# StageStack

**Purpose:** front stage / back stage, the default FULL pattern when the hook is an app moment: what the user does, what happens behind it, and what it costs, all on one tall frame. A `SystemCanvas` world (`SystemCanvas.md`) built on `PhoneMockup`.

**Stages** (`stagesFor()`, world px = the FULL safe area at zoom 1; three layers in `pipeline/visual-grammar.md`)
| Stage | Where | Layer |
|---|---|---|
| front | top 40% | **anchor:** the phone; `screen` shows the taps and state |
| back | down to the caption band | **mechanism:** `data` nodes, edges, packets, states |
| payoff | under the band (screen space) | **payoff:** a running figure, then `done` on its word |

- The phone is node `phone`. Requests travel **down** (an edge from `phone`); replies travel **up** (`reverse: true`) and the screen changes on the landing frame.
- **The answer is one object:** `reply` flies a pill from a back-stage node into the phone and hands over to `screen`'s own message (show it from `land`). Don't also label a reply packet.
- **Camera:** `shots` focus `all`, `front`, `back`, `payoff` or node ids. Push into the back stage for detail, pull back to show both. The payoff is drawn in **screen space**: no push can move, hide or cut it; in SPLIT it takes the card's bottom strip.
- **FULL ↔ SPLIT:** `layout`, as in any world. `keepOut={null}` only if the caption rule moves captions below the visual.

**Example, OTP rate limit** (`projects/full-layout-demo`, 10 s): "Resend OTP" tapped 3× → 3 packets fall → limiter `taps: 1 of 3` → `2 of 3` → `3 of 3` + LIMIT HIT (warning state, SMS gateway dims) → "Too many attempts" flies back up and the phone shows it → payoff: SMS bill stops at ₹0.40, "3rd SMS never sent" (sample price).
| anchor | mechanism | payoff |
|---|---|---|
| OTP screen, 3 taps | limiter counts 1→2→3, blocks | bill stops; 3rd SMS never sent |

**Gotchas**
- A phone 600x496 leaves ~320 px of screen: keep `OtpScreen` at `u={1}` or the toast spills over the bezel.
- A packet label parks mid-wire on its own packet: `labelDx` / `labelDy` park it beside the wire.
- Press first (`OtpScreen` tap), send the packet 6 f later; land the payoff figure ≥ 8 f before a camera move.
- Push in only on the node being talked about (`maxZoom` ≤ 1.4), and be back on `all` before the phone changes.
