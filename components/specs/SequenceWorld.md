---
code: components/code/worlds/SequenceWorld/SequenceWorld.tsx
props: "data (SequenceData), shots?, overviewAt, layout, frames, overview"
preview: components/code/worlds/SequenceWorld/preview.png
variants: "self message, payload close-up (token split + CodeCard, or render)"
last_used: world-kits-demo
---
# SequenceWorld

**Purpose:** a protocol between parties as a world (OIDC, OAuth, webhooks, payments). Base: `components/specs/WorldBase.md`.

## Data
- **Actors** `{id, label, logo | glyph, at?}`: columns, official logos. Their headers stick to the top while the camera moves down.
- **Messages** `{id, from, to, at, label, payload?, dashed?, tone?, latencyMs?, dur?, n?}`: a packet flies between lifelines, its label and payload chip staying on the line; older rows dim. `from == to` is work an actor does itself. `n` is a spoken step number.
- **States** on actors (`WorldBase` states).
- **Zooms** `{at, out, from, title, token?, code?, render?}`: the close-up grows out of message `from`, over a dimmed world, and shrinks back. `token` shows the whole string, splits it at `splitAt` and lights a part at `litAt` (a JWT); `code` hands off to `CodeCard`; `render` hosts any component.

## Camera
Default `followShots`: each message as it leaves; `overviewAt` pulls back. Pass `shots` to take over. Keep labels short (about 20 characters): two columns apart, 31 px text renders near 23 px.

## Rules
- An older label, chip or actor header fades out before the frame or card edge would cut it.
- Flows must be technically right (who sends what to whom, which hop is a redirect). Example tokens and claims are marked "example".

**Supersedes:** SequenceFlow (its spec stays).
