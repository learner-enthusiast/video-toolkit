---
code: components/code/SearchPanel/SearchPanel.tsx
preview: components/code/SearchPanel/preview.png
props: "SearchPanel: w, h, title, children; SearchRow: children, at, good, bad"
variants: "hosted list and result rows"
last_used: system-design-of-ai/data-04-hybrid-search-21
---
# SearchPanel

**Purpose:** Sized panel with staggered result rows and success/failure emphasis.

**Props:** SearchPanel: w,h,title,children; SearchRow: children,at,good,bad.

**Look and motion:** Theme tokens, sized node, caller-supplied word cue frames, eased reveals. The host world carries the exit.
