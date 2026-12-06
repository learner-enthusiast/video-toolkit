# RazorBlades

**Purpose:** the razor/blades analogy inside the Ergo node. The 1.1T `ModelBlock` morphs into a razor (`$0` tag stays), blades stack beside it with `$` tags, relabel keys turn it into Redis / AWS and back.

**Props (amazon-ergo, local/ErgoNode):** `razorAt`, `razorOut` (morph window), `bladeAt: number[]`, `relabel?: {at, razor, blades}[]`, `collapseAt`, `meterAt`.

**Look:** accent razor, ink blades with small `$` tags; brand 1 colours only.

**Motion:** cross-morph (scale/rotate, 12 f), blades stagger 8 f with spring, collapse into one chip on `collapseAt`.
