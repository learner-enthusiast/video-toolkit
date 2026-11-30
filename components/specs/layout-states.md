# Layout states (HEAD / FULL / SPLIT)

**Purpose:** the three-state layout system. Every beat is in exactly one state. There is no default; pick per beat from what the viewer must understand. `brand.md` (Layout) is the rule, this file is the build spec.

**Aspect scope:** a reel (final length ≤ 2:59) is designed and laid out for 9:16 (1080x1920) only: no dual-layout composition, no 16:9 safe-area checks, no landscape variant. Every "16:9" rule below is **long-form only** (> 3:00) and is kept for those videos.

**Props:** `face` track, `segments` (picture cuts), `worlds` (name → the beats it spans), `states` (HEAD | FULL | SPLIT, each with `from`/`to` frames, from the script's `[B07 | mm:ss–mm:ss | STATE]` cues), `transition` per switch (`cut` | `wipe`), `dark` flag for punch moments.

**The states**
- **HEAD:** my face fills the frame; captions and lower-thirds on top. For story beats, emotion, reactions, transitions, punchlines.
- **FULL:** the graphic fills the whole frame, my face is hidden, my voice continues. For flows, code, timelines, comparisons, data, anything dense. 9:16 card: ~972x1400 inside the margin; draw scenes in the fixed 972x971 space centred in it so a scene can also live in SPLIT, and scale a sparse scene up (×1.35 from the card's top-left) so it doesn't look empty.
- **SPLIT:** graphic on top, my face below (`components/specs/ReelSplit.md`). For a simple graphic (one card, a short list, a number, a punchline pointing at a visual) while my delivery matters. Never dense code or detailed diagrams: those go FULL.
- Mix all three. A video that stays in one state for most of its length is wrong; HEAD is for the story, FULL for the concept, SPLIT for the reaction on a simple visual.

**Hook cue** (9:16 reels; rules: `pipeline/hook.md`). A block before the first beat. It has no beat ID and nothing in it is spoken:
```
[00:00–00:04 | SPLIT | HOOK]
HOOK TEXT: 100 PEOPLE ON ZOOM. / WHY DOESN'T YOUR WIFI DIE?
HOOK SWAP @3.8s: 3 DESIGNS. 1 SURVIVES.
HOOK VISUAL: 100-tile Zoom grid, one tile "Uncle (muted)", wifi icon full bars at ~2s
```

**Transitions**
- **Cut:** a hard cut, only on a beat boundary or on an emphasised word. Pair it with a 100% ↔ ~108% punch change so it also hides a jump cut.
- **Types** every transition has: `pipeline/motion.md` (camera move, morph, match cut, vendored transition, this wipe, or a logged hard cut; no fades).
- **Wipe:** a brand-style fluid wipe: the incoming state slides or scales in on one ~0.4 s spring (or ease-in-out) over the outgoing one; orange edge optional. Never linear, never a cross-dissolve.
- HEAD ↔ SPLIT and FULL ↔ SPLIT can morph shared rects (video rect, card) with the SPLIT spring; HEAD ↔ FULL is a cut or wipe.
- Switch only where a concept starts or ends. Never mid-sentence unless the cut lands on an emphasised word.

**Caption placement** (captions stay on in every state except during the hook; never over a graphic's key element; every 9:16 caption stays in the safe zone, `pipeline/hook.md`)
- HEAD, 9:16: lower third on an off-white block ending by y 1248, clear of the chin, else above the head. Compute from the face track (see `components/specs/Captions.md`).
- HEAD, 16:9 (long-form only): bottom centre inside the safe margin, ≤ 2 lines.
- SPLIT, 9:16: the off-white strip between the card and the docked head.
- FULL, 9:16: centred near y 1185, with y 1120–1248 kept free of key content, clear of the graphic's key element. 16:9 (long-form only): bottom centre, over a part of the card with no content, or on an off-white block.
- Hide captions for the first ~9 frames of a morph and fade them back in.

**WORLD beats** (one persistent world across beats; `pipeline/motion.md`, acts)
- **Cue:** `[B08–B13 | FULL | WORLD: kolkata-map]` over the act's beats, or `| WORLD: kolkata-map]` on each beat's own tag. Optional per-beat note: `CAMERA: <from> → <to>, on "<word>"`.
- Consecutive FULL beats with the same world name share **one mounted component** (a `MapWorld`, a `Scene3DWorld` or a big canvas moved with `camera()`). The camera moves between beats; the world never remounts, fades or re-enters.
- **No card chrome** unless the beat needs it: the world fills the frame. Labels, tags and an evidence card sit on top, and leave when their beat ends. The state stays FULL (my face hidden), with captions in the FULL band over a calm part of the world; keep the right ~15% and bottom ~20% clear of anything that must be read.
- Between beats the world carries state: what a beat drew stays, morphs or dims; it doesn't vanish and get redrawn.
- A beat may leave to SPLIT or HEAD and come back: the camera resumes where it was.

**Framing the talking head**
- Portrait phone footage (1080x1920): face centred, safe margins for 9:16 UI: face out of the top ~12% and bottom ~20%, nothing important in the right ~15%.
- HEAD, 9:16: the portrait source natively. A landscape source is face-tracked and centre-cropped to portrait (`FaceTrackedCrop`).
- HEAD, 16:9 (long-form only): crop if the source is ≥ 1440 px wide, otherwise `PresenterSplit`.
- SPLIT, 9:16: a landscape source is a 16:9 window scaled to 1080 wide; a portrait source gets a face-tracked head-and-shoulders square (face ~40–60% down the crop) on a blurred, darkened copy filling the sides. A 16:9 crop of a portrait frame cuts forehead and chin.
- Never stretch me; never cover my face with a graphic or caption.

**Gotchas**
- Compute every rect for the three states in one geometry module; components get rects, never invent positions.
- A graphic that lives in both FULL and SPLIT is drawn once in card-local coordinates and scaled, never redrawn.
- Hiding my face in FULL does not change the audio: the voice WAV keeps playing on the output timeline.
- FULL card chrome (`vectorless-rag`, `work/remotion/src/lib/layout.tsx`): 9:16 FULL card (older layout: keep its y 1120–1248 free for captions) = 972x1320 = 150 px header (small-caps kicker + serif orange title per beat) + the 972x970 scene space + a 200 px footer. The footer pins the story's question as a chat bubble beside the character's avatar, so every diagram reads as an answer to it; it also fills the "sparse FULL scene" gap without scaling the scene. Long-form 16:9 keeps the plain 972x970 card (no chrome) with me in the right panel.
- HEAD ↔ FULL as a wipe: an off-white full-frame sheet with an orange bottom edge slides down over the head on the layout spring while the card rides in with it; once settled, the talking head is simply not rendered until the next HEAD/SPLIT (5,355 frames with 12 FULL beats rendered in 5 m 50 s at concurrency 3).
- A dark punch shorter than ~1 s right before a HEAD beat (hook "Wrong." → credit): keep the current state and only flip it to dark (SPLIT dark) instead of cutting to FULL dark and back; two layout jumps in under a second read as a glitch.
- Model the layout as keys `{at, mode, dark?, cut?}`; a key with the same mode and `dark` + `cut` gives the hard "it's wrong" stop inside a FULL beat.
