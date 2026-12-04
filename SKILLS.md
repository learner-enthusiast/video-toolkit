# Skills

Third-party skills used by this toolkit, at project level in `.claude/skills/`. `CLAUDE.md` and `brand.md` win over every skill's defaults (see "Skill priority" in `CLAUDE.md`).

| Skill | Source | License | Added | In git? |
|---|---|---|---|---|
| `frontend-design` | [anthropics/skills](https://github.com/anthropics/skills) `skills/frontend-design` @ `dbd4588` | Apache 2.0 (`LICENSE.txt`) | 2026-10-27 | Yes (vendored) |
| `add-zooms` | [louisedesadeleer/add-zooms](https://github.com/louisedesadeleer/add-zooms) @ `34db910` | MIT (`LICENSE`) | 2026-10-27 | Yes (vendored) |
| `cut-video` | [louisedesadeleer/cut-video](https://github.com/louisedesadeleer/cut-video) @ `a5a87a6` | MIT (`LICENSE`) | 2026-10-27 | Yes (vendored) |
| `clipify` | [louisedesadeleer/clipify](https://github.com/louisedesadeleer/clipify) @ `5f6b75e` | MIT (`LICENSE`) | 2026-10-27 | Yes (vendored) |
| `scriptwriting` | [salomonMuriel/media-production-skills](https://github.com/salomonMuriel/media-production-skills) `skills/scriptwriting` @ `6ba4284` | MIT (`LICENSE`) | 2026-11-18 | Yes (vendored) |
| `motion-design` | [LottieFiles/motion-design-skill](https://github.com/LottieFiles/motion-design-skill) `skills/motion-design` @ `d77a9fc` | MIT (`LICENSE`) | 2026-11-28 | Yes (vendored) |
| `remotion-bits` | [av/remotion-bits](https://github.com/av/remotion-bits) `skills/remotion-bits` @ `de35fda` | MIT per `package.json`, README and npm; upstream ships no LICENSE file (`LICENSE-NOTE.md`) | 2026-11-28 | Yes (vendored) |
| `remocn` | [Remocn/remocn](https://github.com/Remocn/remocn) `plugins/remocn/skills/remocn` @ `f6aee74` | MIT (`LICENSE`) | 2026-11-28 | Yes (vendored) |
| `remotion-*` (14 skills: best-practices, captions, create, docs, elements, interactivity, license, maps, markup, multimedia, render, saas, studio, upgrade) | [remotion-dev/skills](https://github.com/remotion-dev/skills) @ `a3f4098` | None stated (no LICENSE file, no `license` in `package.json`) | 2026-10-27, refreshed 2026-11-28 | No. Downloaded by `/setup` (`skills-remote.json`); gitignored |

All skills are **repo-level** (`.claude/skills/`). Never install one with `-g` or into `~/.claude/skills`.

Component **code** from remotion-bits, remocn and RemotionUI is vendored separately in `components/code/vendor/<lib>/` (source, commit, license and local changes in each `README.md`).

Upstream license files are kept inside each vendored skill folder.

**Toolkit skills** (written here, not third-party): `/setup`, `/new-video`, `/coding-video`, `/reel`, `/carousel` (turns a reel's `script.md` into a 6–8 slide 1080x1350 Instagram carousel with PDF, caption and alt text), `/hindi-twin` (the Hindi twin of a delivered reel, `pipeline/hindi-twin.md`; `disable-model-invocation: true`), and `/motion-refs` (the swipe file, `motion-refs/README.md`; `disable-model-invocation: true`).

## Downloaded, not committed
Hosted skills and code used **unedited** are listed in `skills-remote.json` (repo, pinned commit, paths taken, target folder, license, content hash). `/setup` runs `vt-python tools/fetch_remote_skills.py`, and every target is gitignored, like `node_modules`.
- **Once I edit a hosted skill, it moves to vendored-in-git:** remove its manifest entry and `.gitignore` line, commit the folder with its license, and record the change under "What I changed".
- Bump a pin: change `commit`, take the new `sha256` from `--hash <name>`, then fetch with `--force`.
- Edits never open a downloaded skill's own docs: what a video needs is in a toolkit spec under `components/specs/`.

| Downloaded item | Source | License | Spec |
|---|---|---|---|
| `.claude/skills/stickman-video/` (only its engine, `assets/engine/`, is used; `.claude/settings.json` sets it to `user-invocable-only`, so only I can start it) | [nispa/stickman-video](https://github.com/nispa/stickman-video) @ `c2ede0f` | MIT, © 2026 nispa (`LICENSE`) | `components/specs/StickFigure.md` |
| `components/code/vendor/agent-shuriken/` (only `InkPrimitives.tsx`; its skills and `production.json` workflow are not installed) | [cardene777/agent-shuriken](https://github.com/cardene777/agent-shuriken) @ `e2aea76` | MIT (`LICENSE`) | `components/specs/HandDrawn.md` |

## How the skills fit together
- `/coding-video` and `/reel` use `/cut-video` as the cutting engine for take selection, and `/add-zooms` for punch-ins on emphasised words that also hide jump cuts.
- Use `/clipify` to turn a long video into reels. Each clip then goes through `/reel`.
- Background music is `pipeline/music.md` for every video skill: I choose the track, tools mix and check it. No skill's music defaults apply.
- The Remotion skills drive how compositions are built (`remotion-maps` for map worlds). `frontend-design` sets taste only where `brand.md` leaves a choice open.
- **Motion:** `pipeline/motion.md` holds the toolkit's rules; `motion-design` gives timing, easing and choreography; `remotion-bits` covers camera and Scene3D worlds; `remocn` covers transitions, backgrounds and text reveals. Check `components/code/` before either library. None of them is a video workflow: `/reel` and `/coding-video` stay the only ones.
- **World kits** (`components/worlds.md`) are our own code on Remotion (`pipeline/visual-grammar.md` picks one). Their libraries are npm, per project, only via scaffold flags, never vendored:

| Package | Flag | Version | License | Used by |
|---|---|---|---|---|
| `codehike` ([code-hike/codehike](https://github.com/code-hike/codehike)); brings `@code-hike/lighter`, `diff` | `--code` | 1.1.0 | MIT (npm `license`; repo license MIT) | CodeMorph, DataStructureCanvas |
| `@remotion/lottie`; peer `lottie-web` 5.13.0 (MIT) | `--lottie` | `REMOTION_VERSION` | Remotion's own license | LottieClip |
| `@remotion/paths` | always | `REMOTION_VERSION` | Remotion's own license | packets, edges |

  `remotion-dev/template-code-hike` (@ `9e47d09`) was **not** used or copied: its `package.json` says `UNLICENSED` and it has no LICENSE file (2026-11-28).
- `/motion-refs` runs `tools/motion_refs/refs.py` with the global `yt-dlp` and `ffmpeg`. Its frames are study only and gitignored.
- `/scriptwriting` writes and tightens `script.md` (hooks, AI-phrase scan, timing). The template format and series rules win over it.
- Sources, licenses and local changes are listed in `SKILLS.md`.

## Considered, not added (2026-12-04)

| Candidate | Why not |
|---|---|
| animated-diagram | SystemCanvas, FlowDiagram and PromptStack cover it |
| animate / cut-paper | The cut-paper look fights our brands |
| digitalsamba toolkit | CompareSplit, Bubble and ChoicePills cover it |
| Manim | Not now; revisit for DSA videos |
| remotion-maps | Already installed; use MapWorld (`--maps`) |

## What I changed

**All three video skills (add-zooms, cut-video, clipify)** now start with a "Linux adaptation (video-toolkit)" section, and the commands below it were rewritten:
- `brew` → `apt` / `/setup`, `open` → `xdg-open`, `-hwaccel videotoolbox` → `-hwaccel cuda`.
- `libx264` / `h264_videotoolbox` → `h264_nvenc -preset p5 -rc vbr -cq 20 -b:v 0`.
- `whisper` / `mlx_whisper` → `gpu-run whisper-ctranslate2 --device cuda --compute_type float16` (faster-whisper).
- `python3` → `vt-python` (the shared user venv).
- `/tmp/...` and `<source_dir>/..._out/` → `projects/<name>/work/<skill>/`, because `raw/` is read-only.

**add-zooms**
- Removed the references to the sibling Tella skills, which aren't installed.
- Encodes on the GPU by printing the filtergraph (`zoom_lib.py filter`) and running ffmpeg with NVENC, because `zoom_lib.py render` hard-codes libx264. The scripts are unchanged.
- Uses punches and ratchets only. Ken Burns is skipped (the engine ramps it linearly, which CLAUDE.md bans); slow pushes are done in Remotion with ease-in-out.
- Left out `install.sh` (it symlinks into the global `~/.claude/skills`) and the 4 MB `docs/comparison.gif`. README updated to match.

**cut-video**
- Frontmatter `description` narrowed to toolkit terms (take selection and tightening for `/reel` and `/coding-video`), so generic edit requests don't trigger it.
- MFA is no longer auto-installed via brew + conda. `/setup` installs it once (Miniforge in batch mode, conda env `mfa`, `~/bin/mfa` launcher, `english_mfa` models), and the skill checks for it and stops if it's missing.
- The Tella-upload cross-check is replaced with a second local ASR. Nothing is uploaded.
- "Render without approval" is kept, but the toolkit's rough-cut checkpoint still applies.
- The pause lengths in `CLAUDE.md` → House numbers override the skill's gap table and its inside-take trim rule. Default tone for tutorials is `balanced`.
- Token diet (2026-11-20): `SKILL.md` keeps every rule, threshold, padding and order but drops the incident stories. Moved to `references/`: `upstream-notes.md` (the stories and reasoning, verbatim), `manual-editor.md` (Step 3.5, only when I ask), `benchmark.md` (calibration video), `2a-legacy.md` (history; the gap table itself stays in 2a).

**clipify**
- `disable-model-invocation: true`: only I start it (`/setup` has the same setting).
- Choose components from `components/index.md` first (every spec by intent, ✓ = saved code in `components/code/`); single rows from `grep -i '^| \[<Name>\]' components/index-full.md`, never the whole `index-full.md`; open only the specs you will use.
- Captions follow `components/specs/Captions.md` instead of the opus/karaoke presets.
- 16:9 → 9:16 reframing (of a landscape source) prefers `components/specs/FaceTrackedCrop.md`.
- Output is 9:16 only (clips are reels, `CLAUDE.md` → House numbers); the 9:16 / 16:9 / 1:1 question is skipped unless I ask for another format.
- Each clip continues through `/reel`.
- Token diet (2026-11-20): action mode (Step 1B), split-screen (4b) and time-warp (4c) moved verbatim to `references/` (`action-mode.md`, `split-screen.md`, `time-warp.md`), with a one-line pointer each. Step 1.5 verify frames go through the vision subagent.

**motion-design** (2026-11-28)
- Added a "video-toolkit adaptation" section at the top: its timing, easing, choreography and Disney principles apply to video beats; the UI-only parts and the Creator MCP section don't; no linear motion; `brand.md` and `pipeline/motion.md` win.
- Frontmatter `description` narrowed to motion for this toolkit's video beats (storyboard, motion-test review). Upstream's "any motion work, CSS, GSAP, Lottie" trigger is gone. The body is unchanged.

**remotion-bits** (2026-11-28)
- Added a "video-toolkit adaptation" section: our library is `components/code/vendor/remotion-bits/` (no jsrepo, no global CLI, no MCP server); colours from `theme.ts`; timing from cue frames.
- Frontmatter `description` narrowed to camera / `Scene3D` / multi-step world scenes. Added `LICENSE-NOTE.md`. The body and `references/` are unchanged.

**remocn** (2026-11-28)
- Only the `remocn` skill. Not installed: the Claude Code plugin and its `video`, `add`, `setup` and `changelog` skills.
- Removed the "Composing a video" section and `references/` (full-video recipes): `/reel` and `/coding-video` are the only video workflows.
- Added a "video-toolkit adaptation" section (scratch-dir `shadcn add`, vendor and adapt, no glitch or light leaks). Frontmatter `description` narrowed to transitions / backgrounds / text reveals.

**frontend-design**
- Added a note: use it for web-style visuals in compositions, and defer to `brand.md` (one grid, radius, shadow and border).

**scriptwriting**
- Copied only `skills/scriptwriting/` (`SKILL.md` and `references/`) plus the repo's root `LICENSE`. No other skill from that repo.
- Frontmatter `description` narrowed to writing, rewriting, tightening or critiquing a video `script.md`, a hook or on-screen text for this toolkit. The ads/podcast/launch-film list and the `video-director` sentence are gone.
- In the body (`SKILL.md` and `references/craft.md`), the `video-director` and `voice-direction` mentions now read: `/coding-video` and `/reel` turn the script into a video; I record it myself on camera.
- New "Toolkit adaptation (video-toolkit)" section right after the frontmatter, which wins over the rest of the skill:
  - Priority: `CLAUDE.md`, `brand.md`, `series/<playlist>.md` and the `templates/script-*.md` format win.
  - Reads `SKILL.md`, `hooks.md` and `craft.md` always; `structures.md` only to choose a structure, `formats.md` only for a beat sheet (replaces upstream's "read every file" rule).
  - Opener and closer: `CLAUDE.md` → House numbers (hook first, no greeting); the closer replaces the CTA and loopable-ending rules.
  - Toolkit hook style (one direct question or promise line, `pipeline/hook.md`; replaced the playful everyday-moment hook on 2026-11-30) with five examples at the top of `hooks.md`; "greetings" left its anti-hook list because no opener has one. A Delivery section (one idea per breath, 1–2 power words, `/` and `//`).
  - Pace and word cap: `CLAUDE.md` → House numbers; cut points when over.
  - Short-form path for every video (≤ 3 min), but research and the facts file (`work/facts.md`) are never skipped.
  - Story with depth; AI System Design episodes map the series format onto ABT (normal flow / where it breaks with LLMs / the fix).
  - Toolkit template format with `[B07 | mm:ss–mm:ss | HEAD|FULL|SPLIT]` beat tags and cues instead of the A/V two-column format; `**Message:**` line at the top of `script.md`.
  - Ignores the TTS spoken layer, voice casting, localisation and the Spanish sections.
  - Token diet (2026-11-20): upstream's superseded Step 0 ("read every file") moved to `references/upstream-step0.md`; the topic table stays.
  - Keeps the three-track hook, recognition ladder, re-hooks every 5–8 s, AI-tells bans (no em dashes), swap test and fact audit as-is.

## What each one runs on this machine

- **frontend-design:** nothing. It's instructions only.
- **scriptwriting:** nothing. It's instructions only.
- **add-zooms:** `ffprobe`/`ffmpeg` (zoompan), faster-whisper, and its own `scripts/zoom_lib.py` (stdlib only).
- **cut-video:** `ffmpeg`, faster-whisper, MFA (`~/bin/mfa`, CPU), optional `praatio`, and `make_review.py` (writes a local HTML editor, no server).
- **clipify:** `ffmpeg`, faster-whisper, and small numpy scripts (`analyze.py`, `build_pan.py`, `build_ass.py`, `audio_align.py`, `detect_transients.py`).
- **remotion-\*:** instructions only. Remotion itself is installed per project inside `work/`.
- **motion-design, remotion-bits, remocn:** instructions only. They mention optional network tools (Creator MCP, `npx remotion-bits`, remocn.dev docs, `shadcn add`); nothing runs by itself.

None of the vendored scripts make network calls. I checked their imports and subprocess calls before adding them.

## Ideas borrowed (not vendored)

Rewritten for this toolkit, no source text copied.

| Source @ commit | What was taken | Where it went |
|---|---|---|
| [imtamiliniyan/claude-video-skills](https://github.com/imtamiliniyan/claude-video-skills) @ `69b8f5f` (MIT) | SFX synthesis recipes and the event-to-sound pattern | `pipeline/sound.md` |
| [haidrrrry/claude-remotion-skill](https://github.com/haidrrrry/claude-remotion-skill) @ `1dcbe5e` (MIT) | SFX timing rules | `pipeline/sound.md` |
| [salomonMuriel/media-production-skills](https://github.com/salomonMuriel/media-production-skills) @ `6ba4284` (MIT) | Music licence rules and voice ducking; the restate test | `pipeline/music.md`; `pipeline/qa.md` |
