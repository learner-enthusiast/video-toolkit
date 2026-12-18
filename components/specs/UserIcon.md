---
code: components/code/UserIcon/UserIcon.tsx
props: "User: size, state idle|talking|waiting, at, phase, color, bubble, ink · Users: n, size, at, step, color, state, gap"
variants: "idle · talking (typing dots) · waiting (dim, looking around)"
last_used: system-design-of-ai/data-03-ingestion-20
---
# UserIcon

**Purpose:** show users as people, not dots. Wherever a frame talks about users: "2 users" is two icons, a count gets a row or crowd, anything a user owns (chat, request, memory block, lane) carries its icon.

- Pops in at `at`, breathes always; `talking` shows typing dots; `waiting` dims and looks around. `phase` desynchronises neighbours.
