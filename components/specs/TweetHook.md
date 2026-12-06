# TweetHook

**Purpose:** Hook visual: a captured post card slides up in the hook band, two marker sweeps on the spoken phrases, a `$0 FREE` stamp, slow push-in, exit at `end`.

**Props:** `rect`, `end`, `src` (capture under public/), `imgW`, `marks` (rect lists per phrase, from the capture's boxes.json), `markKeys` [two phrase keys], `sweepAt` [f, f], `stampAt`.

**Notes:** Never alter the capture; marks come from the saved boxes. Code: `components/code/TweetHook/TweetHook.tsx`.

Used in: amazon-ergo (Brand 1).
