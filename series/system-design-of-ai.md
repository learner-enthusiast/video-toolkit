# Series: System Design of AI

Tracked rules for every episode in `projects/system-design-of-ai/<NN>-<topic>/` (the `projects/` folder is gitignored, so the rules live here). They add to `CLAUDE.md` and `brand.md`; where they differ for this series, this file wins on content and format, never on the brand look (`brand.md`) except the choices named below.

**Default world:** SystemCanvas (the spine; `pipeline/visual-grammar.md`). One architecture built across the three parts: the normal flow, the same diagram breaking, the fix on it.

**Topics:** tracked in my sheet "AI System Design Shorts – 110 Topics" (no integration; I give you the topic).

**Format of every episode (3 parts, in this order)**
1. **How the normal / traditional flow works.** The old flow gets real explanation time, not a one-line setup: walk through each step of how it works without AI.
2. **Where it breaks with AI / LLMs.** Show the exact point of failure (latency, cost, state, size, nondeterminism…) with the same diagram, so the break is visible.
3. **How to solve it.** The fix, shown on the same diagram.

**Money rule:** Every episode carries a business case in rupees (wasted AI spend, retries, lost or churned customers) with concrete numbers, sourced or clearly marked as illustrative, and ties each fix back to what it saves. Every rupee and token number on screen must match the script and the episode's `work/facts.md`.

**Explaining style** (new episodes, English and Hindi), in this order:
1. Hook question.
2. "AI System Design, part N."
3. An everyday observation: how humans do it.
4. "Let's understand…"
5. Why it's harder for AI: name each part in one line.
6. A problem.
7. Name it: "this is called X."
8. The fix.
9. Name it.
10. "But": the next problem, with one concrete spoken example showing both ways it fails.
11. The fix.
12. Name it. Repeat steps 10–12, 2–3 times in all.
13. What's next.
14. A one-line recap.
15. "Bye bye, sayonara!"

It sits inside the 3-part flow above (normal → breaks with AI → fix). The money rule still applies: money goes inside a problem beat as 1–2 lines (the ₹ cost).

**Story and characters (RETIRED for new episodes; kept as history)**
Neither the Taarak Mehta avatars nor the junior-dev "you" story applies to a new episode. The rules below, and the exceptions in the Episodes table, record how earlier episodes were told.
- **From #05 on (current rule):** no Taarak Mehta characters and no avatars of them. Each episode is a simple-product story from the perspective of a junior dev who knows a little about the topic, told to the viewer as "you" ("you're the junior dev at…"). Other people (e.g. "your lead") appear only as generic, name-less elements (an initials chip, a chat sender), never a face.
- #01–#04 (legacy): told with Taarak Mehta Ka Ooltah Chashmah characters as role-players, only as simple, generic illustrated avatars with name labels in the brand style; no show stills, clips, logos or actor likeness, ever.

**Length and hook**
- Opener per `CLAUDE.md` → House numbers: hook → the spoken series tag "AI System Design, part N." (new episodes; this wording replaces "number N") with `SeriesTag` (`series="AI System Design"`, `episode={N}`) → content. The hook is a question (Explaining style; `pipeline/hook.md`).
- Legacy (older recordings only): a recorded "Namoshkar!" stays after the hook, or after a recorded tag; if it was recorded first, move that take there (`pipeline/take-selection.md`).
- Close per `CLAUDE.md` → House numbers (the recap is the payoff of the hook), before the end card.
- 9:16 short; length per `CLAUDE.md` → House numbers.

**Visuals**
- Layout states per `brand.md` (HEAD / FULL / SPLIT); creative direction per `CLAUDE.md`.
- Server-side code cards are tagged **"server"** (small pill on the card).
- Every "this is called X" moment gets the `Stamp` component, and the term X is a caption accent word. The Hindi twin uses the same English term in both.
- Official tech logos for every named technology, reused from or added to the shared `icons/` library (`icons/icons.md`).
- Caption highlights are **orange** (`#E4572E`).

**End card**
- Series tag **"AI System Design · #N"** (N = the episode number).
- A next-episode tease: one line naming the next topic.
- Plus the standard links from `brand.md`.

**Deliverables:** the standard set from `CLAUDE.md` for reels (main video and cover/thumbnail, a trailer and a carousel only if the prompt asks, all 9:16 only; SRTs, ChatGPT kit, social JSON). No 16:9 output. Put "AI System Design · #N" in the social copy and thumbnail.

**Episodes**
| # | Folder | Topic |
|---|---|---|
| 01 | `projects/system-design-of-ai/01-streaming/` | Streaming |
| 02 | `projects/system-design-of-ai/02-token-rate-limiting/` | Token rate limiting. Exception: no Taarak Mehta characters and no avatars; told in plain second person ("you're building an e-commerce app"). |
| 03 | `projects/system-design-of-ai/03-semantic-caching/` | Semantic caching |
| 04 | `projects/system-design-of-ai/04-cost-metering/` | Cost metering. Exception: no Taarak Mehta characters; told with real companies (OpenAI, Replit, Cursor) and "you". Real people only as name + role text on quote cards. |
| 05 | `projects/system-design-of-ai/05-model-routing/` | Model routing. Exception: no Taarak Mehta characters; told in second person ('you're a junior dev at a startup that sells an AI code reviewer'); real companies (Kilo Code, Tessl) only as name + logo + source cards. |
| 06 | `projects/system-design-of-ai/06-cancellation/` | Cancellation (abort the LLM stream when the client leaves). Exception: no characters; plain explanation. |
| 07 | `projects/system-design-of-ai/07-provider-failover/` | Provider failover (retries, circuit breaker, fallback chain across LLM providers). Exception: No Taarak Mehta characters and no character avatars; told in plain second person ('you're a junior dev at an instant-loan app'). |
| 08 | `projects/system-design-of-ai/08-long-running-requests/` | Long-running requests. Exception: no Taarak Mehta characters and no avatars; told in plain second person ("you're a junior dev at an investing app"), with one phone-call analogy running through the whole episode. |
| 09 | `projects/system-design-of-ai/09-prompt-caching/` | Prompt caching. Exception: no characters; told as "you", a junior dev at an insurance company; KYC analogy. |
| 10 | `projects/system-design-of-ai/10-batch-inference/` | Batch inference. Exception: No Taarak Mehta characters and no character avatars; told in plain second person ('you're the junior dev at a stock trading app'). |
| 11 | `projects/system-design-of-ai/11-max-tokens-and-truncation/` | max_tokens and truncation. Exception: no Taarak Mehta characters; second person (junior dev at a travel startup); real incident only as an anonymous IncidentCard. |
| 12 | `projects/system-design-of-ai/12-Tokenizer-V2/` | Tokenizers (V2, re-recorded script; one folder for English + Hindi; the old edit stays in `12-tokenizers/`). Exception: no characters or avatars; explaining style is observation → normal way → money example → named problem → fixes chained with "But…"; real sources only as name + logo + source cards. |
| 14 | `projects/system-design-of-ai/14-agent-memory/` (Hindi twin `14-agent-memory-hi/`) | Agent memory: how AI remembers you (+ Claude dreaming). Brand 4. Exception: no characters; generic illustrated avatars only; end card "AI System Design · #14" with no next-episode tease (none given). |
| 15 | `projects/system-design-of-ai/15-ai-math/` (Hindi twin `15-ai-math-hi/`) | How did AI get SO good at math (thinking, training with verifiable rewards, checker loop). Brand 4. Exception: one recurring StickFigure learner, no other characters or avatars; hook → "AI System Design, part 15."; three stages; end card "AI System Design · #15" with no next-episode tease (none given). |
| 17 | `projects/system-design-of-ai/17-self-hosting-llms/` (Hindi twin `17-self-hosting-llms-hi/`) | Why companies don't self-host open-source models: the inference engineering layer (KV cache, continuous batching, paged KV, prefix caching, smart routing + disaggregated serving, acquisitions). Brand 4. No characters, avatars or everyday analogies; technical only. End card `AI System Design · #17`, no next-episode tease. |
