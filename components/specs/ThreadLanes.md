---
code: components/code/ThreadLanes/ThreadLanes.tsx
preview: components/code/ThreadLanes/preview.png
props: "w, h, title, labels, activeLabel, waitingLabel, at"
variants: "hosted lock lanes"
last_used: system-design-of-ai/data-04-hybrid-search-21
---
# ThreadLanes

**Purpose:** One active lane at a time; labels and statuses are caller data.

**Props:** w,h,title,labels,activeLabel,waitingLabel,at.

**Look and motion:** Theme tokens, sized node, caller-supplied word cue frames, eased reveals. The host world carries the exit.
