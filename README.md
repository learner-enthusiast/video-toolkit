<div align="center">

# video-toolkit

**A rulebook, a set of tools and a component library for making coding videos with an AI agent.**

You record. The agent cleans, cuts, composes, checks and packages. Under autopilot no approval waits longer than 3 minutes; only real errors stop it.

[![ci](https://github.com/learner-enthusiast/video-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/learner-enthusiast/video-toolkit/actions/workflows/ci.yml)
![reels](https://img.shields.io/badge/reels-9%3A16%20%C2%B7%20%E2%89%A4%202%3A59-E4572E)
![long-form](https://img.shields.io/badge/long--form-16%3A9%20%2B%209%3A16-111111)
![render](https://img.shields.io/badge/render-Remotion-0B84F3)
![transcription](https://img.shields.io/badge/transcription-local%20Whisper-3DA639)

[**Quick start**](#quick-start) ·
[**The pipeline**](#the-pipeline) ·
[**Commands**](#commands) ·
[**Script format**](#writing-a-script) ·
[**The hook**](#the-first-four-seconds) ·
[**QA**](#quality-checks) ·
[**Troubleshooting**](#troubleshooting)

</div>

---

> [!NOTE]
> This repository holds **no videos**. Each video lives in `projects/<name>/`, which is gitignored and stays on your machine. What is tracked here is everything the videos share: rules, workflows, tools, components, icons and skills.

## Start here

Pick what you want to do.

| I want to… | Go to | Command |
|---|---|---|
| Set up a new machine | [Quick start](#quick-start) | `/setup` |
| Make a reel (up to 2:59) | [The pipeline](#the-pipeline) | `/reel <name>` |
| Make a long tutorial or demo | [The pipeline](#the-pipeline) | `/coding-video <name>` |
| Write or tighten a script | [Writing a script](#writing-a-script) | `/scriptwriting` |
| Cut reels out of a long recording | [Commands](#commands) | `/clipify` |
| Make a Hindi version | [Hindi twin](#hindi-twin) | `/hindi-twin` |
| Add or change a component | [Components, brands and icons](#components-brands-and-icons) | |
| Work on the toolkit itself | [Development](#development) | |
| Fix something that broke | [Troubleshooting](#troubleshooting) | |

## Contents

- [What you get](#what-you-get)
- [How it works: the big picture](#how-it-works-the-big-picture)
- [Run a whole edit](#run-a-whole-edit)
- [Quick start](#quick-start)
- [The pipeline](#the-pipeline)
- [Commands](#commands)
- [Writing a script](#writing-a-script)
- [The first four seconds](#the-first-four-seconds)
- [House numbers](#house-numbers)
- [Components, brands and icons](#components-brands-and-icons)
- [Deliverables](#deliverables)
- [Hindi twin](#hindi-twin)
- [Quality checks](#quality-checks)
- [Models, delegation and GPU](#models-delegation-and-gpu)
- [Project memory](#project-memory)
- [Tool reference](#tool-reference)
- [Repository map](#repository-map)
- [Documentation index](#documentation-index)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)

---

## What you get

You bring talking-head and screen recordings plus a script. The toolkit provides a repeatable pipeline that:

| | |
|---|---|
| **Protects your footage** | `raw/` and `assets/` are never modified; all work happens on copies. |
| **Cleans voice first** | A [gate](pipeline/voice-cleaning.md) that fails closed must pass before any transcription of talking-head audio. |
| **Transcribes locally** | Whisper on your GPU. The paid transcription API is never used. |
| **Cuts takes** | Keeps your last complete, clean take of each paragraph, and never drops a script line. |
| **Composes in Remotion** | A shared library of themed components, and "worlds" the camera moves through. |
| **Checks its own work** | Script validators, automated video inspection, and visual QA by a stronger model. |
| **Packages for posting** | Video, subtitles, optional trailer, cover, social copy and optional carousel. |
| **Keeps a record** | Every project turn is logged with decisions, approvals and token usage. |

---

## How it works: the big picture

The toolkit is **not an app you click through**. It is a repository that an AI agent (Claude Code) works inside. The agent reads the rules, calls the skills, runs the tools, and writes everything into one project folder per video. You talk to the agent; the agent does the editing.

```mermaid
flowchart LR
    YOU(["You<br/>record + write script.md"])

    subgraph AGENT["Claude Code session (the editor)"]
      direction TB
      RULES["Rules<br/>CLAUDE.md · brand.md · pipeline/*.md"]
      SKILLS["Skills + subagents<br/>/reel · /cut-video · creative-director · vision-qa"]
      HOOKS["Hooks<br/>session brief · read guard · context guard · token log"]
    end

    subgraph TOOLS["Deterministic tools (0 tokens)"]
      direction TB
      PY["tools/*.py · *.mjs · *.sh<br/>clean · transcribe · cut · capture · QA"]
      BATCH["tools/jobs/batch.sh<br/>heavy jobs in lanes"]
      REM["Remotion + shared components<br/>components/code"]
    end

    subgraph HW["Your machine"]
      GPU["NVIDIA GPU<br/>Whisper · OCR · renders"]
      CPU["CPU<br/>ffmpeg · checks · fallback"]
    end

    PROJ[("projects/name/<br/>raw · work · out · log.md")]

    YOU -- "prompt" --> AGENT
    AGENT -- "runs" --> TOOLS
    BATCH --> GPU
    BATCH --> CPU
    TOOLS -- "read / write" --> PROJ
    AGENT -- "decisions, handoffs" --> PROJ
    PROJ -- "out/ deliverables" --> YOU
```

### The three layers

Every decision comes from one of three layers. Higher layers win.

```mermaid
flowchart TB
    L1["<b>1 · Rules</b> (what must be true)<br/>CLAUDE.md House numbers · brand.md · brands/brand-N.md<br/>pipeline/*.md: one guide per step, each rule has one home"]
    L2["<b>2 · Skills and subagents</b> (how a step is done)<br/>.claude/skills/*: /reel, /coding-video, /cut-video, /hindi-twin …<br/>.claude/agents/: creative-director, vision-qa (Opus)"]
    L3["<b>3 · Tools</b> (doing the work, deterministically)<br/>tools/: Python, Node and shell scripts · tests/ prove them<br/>components/: approved Remotion code with specs"]
    L1 --> L2 --> L3
    L3 -. "lessons from each video" .-> L1
```

When two instructions disagree, the order is: `brand.md` → hard rules (length, never cut a spoken line, never modify raw footage) → the intent of your script's cues → the agent's creative take → skill defaults ([`pipeline/instruction-hierarchy.md`](pipeline/instruction-hierarchy.md)).

### Words you'll see everywhere

| Word | Means |
|---|---|
| **Beat** | One numbered unit of the script (`B07`): a line or two of speech plus what the viewer must see |
| **Layout state** | How a beat fills the frame: `HEAD` (you), `FULL` (graphic), `SPLIT` (graphic above, you below) |
| **World** | One big canvas a whole section lives on, with the camera moving across it (`SystemCanvas`, `MapWorld` …) |
| **Cue** | A named moment tied to a spoken word (`B10.send`); visuals fire on cues, never on fixed times |
| **Stage** | One of Prep, Cut, Compose, Deliver (plus H1/H2 for a Hindi twin); one fresh agent session each |
| **Handoff** | The `### Handoff` block a session writes in `log.md` so the next session can continue with no memory |
| **Gate** | A checkpoint (rough cut, motion tests, final). Under autopilot each auto-approves after 3 minutes |
| **Batch / lane** | A file of heavy jobs run by `batch.sh`; jobs run side by side in lanes: `gpu`, `enc`, `cpu`, `net` |
| **Flag** | Something the agent decided without you, or a check's lead; collected in `work/autopilot/summary.md` |
| **Twin** | The Hindi version of a delivered English reel, made from the same composition |

---


## Run a whole edit

`tools/autopilot.py` runs the whole edit (Prep → Cut → Compose → Deliver, then the Hindi twin's H1 and H2 when there is a Hindi recording) without you. It is plain Python and uses no tokens itself: each stage is a fresh headless Claude session, and the heavy work runs through `tools/jobs/batch.sh`. Full reference: [`pipeline/autopilot.md`](pipeline/autopilot.md).

### How the driver runs a stage

The driver never edits anything itself. It starts a fresh headless `claude -p` session per step and reacts to the **one status line** the session ends with.

```mermaid
stateDiagram-v2
    [*] --> RunStage: next stage from project-state.json
    RunStage --> NextStage: STAGE_DONE
    RunStage --> Batch: WAIT_BATCH file
    RunStage --> Gate: GATE rough_cut / motion
    RunStage --> RunStage: CONTINUE (context handoff)
    RunStage --> Repair: FAIL reason
    RunStage --> Sleep: usage limit
    Sleep --> RunStage: after the printed reset

    Batch --> RunStage: continuation run + job table
    Batch --> Repair: batch failed twice
    Gate --> NextStage: script match passes, ok, or 3 min
    Gate --> RunStage: your change note (fix run)

    Repair --> RunStage: REPAIRED (max 2 per failure)
    Repair --> Stopped: GIVE_UP
    NextStage --> RunStage: more stages
    NextStage --> [*]: all done, summary.md
    Stopped --> [*]: notify you, a re-run resumes
```

- **`CONTINUE`** means the session's context got large (`config/context.json`: autopilot runs hand off at 160k–200k tokens). The next run starts clean from the handoff. Three `CONTINUE`s in a row that changed no work file count as stuck.
- **`WAIT_BATCH … --then-next`** (the final render) lets the next stage start its render-independent work while the render runs.

```mermaid
sequenceDiagram
    autonumber
    participant D as autopilot.py (0 tokens)
    participant C as claude -p (stage session)
    participant B as batch.sh (heavy jobs)
    participant P as projects/name
    participant U as You
    D->>P: set stage in project-state.json
    D->>C: stage prompt + latest handoff
    C->>P: read script, write configs, scenes, log.md
    C-->>D: WAIT_BATCH work/jobs/render.batch
    D->>B: run the batch (lanes: gpu, enc, cpu, net)
    B->>P: outputs + jobs/*.status
    D->>C: fresh continuation run + job table
    C-->>D: GATE motion clip1 clip2 clip3
    D->>U: notify-send + bell
    U-->>D: ok / change note / nothing for 3 min
    D->>C: next stage …
    D->>P: work/autopilot/summary.md at the end
```

### The full run, start to finish

```mermaid
flowchart LR
    S1["1 · Prep"] --> S2["2 · Cut"] --> G1{{"rough-cut gate"}} --> S3["3 · Compose"] --> G2{{"motion gate"}} --> S4["4 · Deliver"]
    S4 --> H1["H1 · Hindi<br/>prep + cut"] --> G3{{"final approval"}} --> H2["H2 · Hindi<br/>map, render, deliver"]
    S4 --> DONE(["summary.md"])
    H2 --> DONE
```

H1 and H2 run only when `raw/` holds a Hindi recording.

### Using it

**1. Prepare the project.** `projects/<name>/raw/` with the recording is enough.

- With no `editing-prompt.md`, the driver saves the newest prompt in `work/prompts/` that names the project (the prompt hook writes these) as `editing-prompt.md`, with the paste wrapper removed. You can still copy `templates/editing-prompt.md` and fill it in yourself.
- Any missing `/new-video` piece (`raw/`, `assets/`, `work/logs/`, `out/`, `log.md`, `project-state.json`) is created. Nothing is overwritten. `script.md` is yours to supply.

**2. Start it.**

```bash
tools/autopilot.py projects/<name> --dry-run   # the plan from the current state; runs nothing
tools/autopilot.py projects/<name> --detach    # runs in its own session; output in work/autopilot/driver.out
tools/autopilot.py projects/<name> --status    # from another tab: stage, last actions, batch jobs, GPU, waiting gate
```

`--detach` survives closing the terminal or the Claude session, so you don't need `tmux`. A second driver for the same project is refused. Without `--detach` it runs in the foreground.

**3. Walk away.** It pauses in three places, for 3 minutes each, then carries on:

| Stop | When | Your reply |
|---|---|---|
| Rough cut | Only when `tools/qa/script_match.py` fails: overall match < 0.90, any line < 0.80, over 2:59, or a flagged retake. Numbers match however they were written or heard ("Curve25519", "April twenty sixteen" = 2016). Auto-approved after 3 minutes, flagged in the summary. | `ok`, a change note, or nothing |
| Motion tests | Always, after Compose's 3 clips. Auto-approved after 3 minutes. | `ok`, a change note, or nothing |
| Final approval | Only with a Hindi twin, before H2, unless `log.md` already has `final=approved`. H1 runs first, so the wait costs no time. Auto-approved after 3 minutes, flagged in the summary. | `ok` records it; anything else stops; nothing approves |

Reply by typing in the driver's terminal or by writing `projects/<name>/work/autopilot/reply.txt`. A change note starts a fix run for that stage, which yields the same gate again.

**4. What it handles on its own.**

- **Usage limits.** A "You've hit your 5-hour limit · resets 1:50am" (or weekly) message on any run is never counted as a failure. The driver notifies you, sleeps until the printed reset (+1 min; a reset that just passed: 3 min; none printed: 30 min) and resumes the same step.
- **Context.** A session that grows past 160k–200k tokens writes its handoff and yields `CONTINUE`; a fresh run picks up. Only 3 runs in a row that changed no work file count as stuck.
- **GPU trouble.** A busy, out-of-memory or broken GPU sends same-output jobs (Whisper, OCR, cleaning, music checks) to the CPU, flagged in the summary; renders never move.
- **Failures.** A failed stage or batch gets up to 2 Sonnet repair runs per failure point. Each repair either fixes this video only, or fixes a toolkit file and runs its tests. Repairs are listed first in the summary.
- **Batches.** A batch re-queued after a fix runs again: it never replays the earlier exit code. A finished stage or batch never runs twice when you re-run the command.
- **Bookkeeping.** The project stage is set before each stage session, so `log.md` books tokens and cost to the right stage.
- **Named cues.** Every render and motion test re-resolves `cue_frames.json` first (`resolve_cues.py --ensure`), and `cues.ts` stops at load if a cue is missing. A cue added after the last timeline step can't break a render halfway.

**5. Resume.** Run the same command again. State lives under `autopilot` in `project-state.json`; it picks up at the pending step.

**6. Read the result.** `projects/<name>/work/autopilot/`:

| File | Contents |
|---|---|
| `summary.md` | Repairs first, then flagged beats, every auto-decision and flag. Read this. |
| `log.txt` | One line per step (time, stage, status, seconds, tokens) and the live progress lines |
| `live.json` | What `--status` reads |
| `driver.out` | The driver's output with `--detach` |
| `script_match.json` | The rough-cut comparison, line by line |

> [!NOTE]
> It never asks questions mid-stage: decisions are logged in `log.md` and flagged in the summary. A real error (GPU check, a recording that fails the voice gate, a missing input) sends a notification and waits 3 minutes; with no reply it is waived and the run goes on (`pipeline/autopilot-failures.md`). Reply `stop` to stop it.

---

## Quick start

> [!IMPORTANT]
> The standing rules in [`CLAUDE.md`](CLAUDE.md) apply to every video. Skim them once before your first project.

### 1. Clone and open

```bash
git clone https://github.com/learner-enthusiast/video-toolkit.git
cd video-toolkit
```

Open the folder in Claude Code, with the repository root as the workspace.

### 2. Set up the machine (once)

Run `/setup`. It checks what is installed, asks before installing anything missing, then checks again. Confirm these three:

```bash
gpu-run nvidia-smi                                # shows your NVIDIA card
vt-python tools/model_verify.py --validate-only   # model routing config is valid
vt-python tools/voice_preflight.py                # voice cleaner prints READY
```

<details>
<summary><b>Prefer to install by hand? What <code>/setup</code> covers</b></summary>

<br>

Full instructions are in [`setup.md`](setup.md).

- A shared Python environment at `~/video-toolkit/venv`, launched with `~/bin/vt-python`
- A separate DeepFilterNet 3 environment (pins in `tools/deepfilternet.lock.txt`)
- FFmpeg and Whisper with CUDA
- The video-inspect stack: PySceneDetect, PaddleOCR (its own environment), MediaPipe, and a local vision model in Ollama
- Playwright and Chromium, installed globally
- `yt-dlp`, for `/motion-refs`
- The skills and code in `skills-remote.json` (the `remotion-*` skills, `stickman-video`, hand-drawn ink primitives), downloaded per clone and never globally
- Optional: `img2pdf`, for carousel PDFs

CLIs and models are installed user-wide. Libraries such as Remotion are installed per project, inside `work/`.

</details>

### 3. Make your first video

```text
/new-video my-first-reel        creates projects/my-first-reel/
```

1. Put recordings in `raw/`, and private files in `assets/`.
2. Write `script.md` from [a template](templates/script-reel.md).
3. Run `/reel my-first-reel` (or `/coding-video` for long-form).
4. Review the rough cut if the agent stops (only when it doesn't match the script).
5. Collect the results from `out/`.

<details>
<summary><b>What a project folder looks like</b></summary>

<br>

```text
projects/<name>/
├── raw/                 camera and screen originals (never modified)
├── assets/              private files you supply
├── script.md            spoken lines + visual cues
├── log.md               prompts, decisions, handoffs, approvals, token use
├── project-state.json   stage, artifacts, approval flags
├── work/                every intermediate
│   ├── remotion/        this video's Remotion project
│   ├── config/          per-video settings the tools read
│   ├── jobs/            heavy-job batches, logs and status files
│   ├── captures/        web screenshots and clips taken from your sources
│   ├── qa/              stills, sheets and check reports
│   └── logs/
└── out/                 finished deliverables only
```

Series episodes live in `projects/<playlist>/<NN>-<topic>/` and also follow `series/<playlist>.md`.

</details>

---

## The pipeline

Four stages, **one agent session per stage**. A fresh session picks up from the latest handoff in `log.md`, which keeps long videos affordable and focused.

```mermaid
flowchart TD
    A(["Record + write script.md"]) --> P

    subgraph P["1 · Prep"]
      P1["Probe footage"] --> P2{"Voice gate<br/>passes?"}
      P2 -- yes --> P3["Whisper + capture sources"]
    end

    P2 -- no --> STOP(["Stop and tell you"])
    P3 --> C

    subgraph C["2 · Cut"]
      C1["Pick takes"] --> C2["Rough cut"]
    end

    C2 --> OK1{{"Rough-cut gate<br/>script match, or you,<br/>or auto-OK after 3 min"}}
    OK1 -- changes --> C1
    OK1 -- OK --> M

    subgraph M["3 · Compose"]
      M1["Storyboard<br/>creative-director"] --> M15["Scenes + sound map"] --> M2["3 motion tests"]
    end

    M2 --> OK2{{"Motion gate<br/>you, or auto-OK after 3 min"}}
    OK2 -- changes --> M1
    OK2 -- OK --> M3["Full render<br/>in the background"]
    M3 --> D

    subgraph D["4 · Deliver"]
      D1["Subtitles, covers, social copy<br/>while the render runs"] --> D2["Final QA on the render"]
      D2 --> D3["Trailer / carousel if asked<br/>save components"]
    end

    D3 --> Z(["out/ is ready to post"])
```

### What each stage reads and writes

Every arrow is a file in `projects/<name>/`. Nothing is passed in memory between sessions, which is why any stage can resume after a crash.

```mermaid
flowchart LR
    RAW[("raw/<br/>recording, screen")] --> CLEAN["work/audio/<br/>clean voice"]
    SCRIPT[("script.md<br/>beats + cues + sources")] --> CAP["work/captures/<br/>screenshots + boxes.json"]
    CLEAN --> TR["work/transcript/<br/>Whisper words"]
    TR --> EDL["work/edl.json<br/>cutlist.md"]
    SCRIPT --> EDL
    EDL --> TL["remotion/public/data/<br/>timeline.json · cues.json<br/>cue_frames.json · face.json"]
    SCRIPT --> SB["work/storyboard.md"]
    SB --> SRC["work/remotion/src/<br/>scenes using shared components"]
    TL --> SRC
    CAP --> SRC
    SRC --> MP4[("out/name_9x16.mp4")]
    TL --> SRT[("out/name_9x16.srt")]
    MP4 --> QA["work/inspect/ · work/qa/<br/>reports"]
    MP4 --> THUMB[("out/thumbnail/<br/>covers + ChatGPT kit")]
    SCRIPT --> SOC[("out/name_social.json")]
```

| Stage | Main inputs | Main outputs |
|---|---|---|
| Prep | `raw/`, `script.md` | `work/audio/` (cleaned voice), `work/transcript/`, `work/captures/` |
| Cut | transcript, script | `work/edl.json`, `work/cutlist.md`, `out/roughcut_preview.mp4`, `work/autopilot/script_match.json` |
| Compose | EDL, script, captures | `work/storyboard.md`, `work/remotion/` (scenes, `timeline.json`, cues), motion tests in `work/qa/motion/`, the final render |
| Deliver | the final render | `.srt`, covers in `out/thumbnail/`, `_social.json`, QA reports, saved components |

<details>
<summary><b>Stage 1 · Prep</b></summary>

<br>

- Probe every original ([`pipeline/probe-and-trim.md`](pipeline/probe-and-trim.md)).
- Pass the voice-cleaning gate ([`pipeline/voice-cleaning.md`](pipeline/voice-cleaning.md)). **No transcription of talking-head audio happens before this**, unless you approve it (under autopilot, not replying to the failure notice approves it).
- Transcribe with Whisper ([`pipeline/transcribe.md`](pipeline/transcribe.md)).
- Capture the pages listed under `## Sources` in your script ([`pipeline/web-capture.md`](pipeline/web-capture.md)).

**How a source gets captured** (`tools/capture_sources.mjs`):

```mermaid
flowchart LR
    U["URL in ## Sources"] --> L{"Live page ok<br/>and quote found?"}
    L -- yes --> OK(["screenshot + boxes.json"])
    L -- no --> BK{"backup: URL?"}
    BK -- "ok" --> OK
    BK -- "no / fails" --> AR{"blocked or gone?<br/>403, 404, timeout"}
    AR -- yes --> WB["Wayback snapshot<br/>of the URL, then the backup"]
    WB -- ok --> OKA(["screenshot, tagged · archive"])
    WB -- fails --> FL(["flagged: supply one in assets/"])
    AR -- "no: paywall, quote missing" --> FL
```

- Export a teleprompter text with `vt-python tools/teleprompter.py projects/<name>`.

</details>

<details>
<summary><b>Stage 2 · Cut</b></summary>

<br>

- Select takes ([`pipeline/take-selection.md`](pipeline/take-selection.md), `/cut-video`).
- Fit the length in order: remove retakes and tighten pauses (every script line stays), then set the speed with `tools/cut/pace.py`: every final is at least 160 wpm (pitch preserved, never slowed down), raised further if the end card still leaves it over the length, up to the cap in your prompt (default 1.3x). Still over at the cap: cut whole lines, fewest first (never the hook, series tag, recap or sign-off), until it fits; each cut line is flagged.
- Pick or audition background music ([`pipeline/music.md`](pipeline/music.md)). You choose the track.
- **Checkpoint:** auto-approved when the script match passes; otherwise you watch the rough cut and say OK (autopilot: auto-OK after 3 minutes, flagged).

**How the rough-cut gate decides** (`tools/qa/script_match.py`):

```mermaid
flowchart TD
    A["Cut transcript"] --> N["Normalise both sides<br/>case, punctuation, numbers as digits<br/>Hindi number words, romanized spellings (twin)"]
    S["script.md spoken lines"] --> N
    N --> M["Fuzzy-match each script line<br/>in order"]
    M --> Q{"overall ≥ 0.90<br/>every line ≥ 0.80<br/>length &lt; 2:59<br/>no retake left?"}
    Q -- yes --> AUTO(["auto-approved, logged"])
    Q -- no --> W(["waits for you<br/>auto-OK after 3 min, flagged"])
```

</details>

<details>
<summary><b>Stage 3 · Compose</b></summary>

<br>

- A `creative-director` subagent writes the storyboard: worlds, acts, camera moves, 2–3 options for each key beat, and a "Creative take" list ([`pipeline/composition.md`](pipeline/composition.md)).
- On a 9:16 reel the hook beat comes first ([`pipeline/hook.md`](pipeline/hook.md)).
- **Checkpoint:** you watch 3 motion tests before the full render ([`pipeline/motion.md`](pipeline/motion.md)).
- Add sound effects and the music bed ([`pipeline/sound.md`](pipeline/sound.md)), then render ([`pipeline/render.md`](pipeline/render.md)).

</details>

<details>
<summary><b>Stage 4 · Deliver</b></summary>

<br>

- Subtitles, plus one trailer if asked ([`pipeline/subtitles.md`](pipeline/subtitles.md), [`pipeline/trailer.md`](pipeline/trailer.md)).
- A fresh final QA pass ([`pipeline/qa.md`](pipeline/qa.md)).
- Thumbnail and social copy, plus a carousel if asked.
- Save components that worked back into the shared library.

</details>

Full policy: [`pipeline/stages.md`](pipeline/stages.md).

---

## Commands

Type these in Claude Code. Skills live in `.claude/skills/`. A skill decides **how** a step is done; `CLAUDE.md` and `brand.md` decide how the video looks and feels.

### Make videos

| Command | What it does |
|---|---|
| `/new-video <name>` | Creates the project folder |
| `/reel <name>` | The 9:16 pipeline, for anything up to 2:59 |
| `/coding-video <name>` | The long-form pipeline, over 3:00 |
| `/hindi-twin` | A Hindi version of a delivered English reel (only you can start it) |
| `/clipify` | Finds clips in a long recording, to turn into reels |

### Work on one part

| Command | What it does |
|---|---|
| `/scriptwriting` | Writes or tightens a script, a hook or on-screen text |
| `/cut-video` | Take selection and pause tightening |
| `/add-zooms` | Punch-ins on emphasized words, which also hide jump cuts |
| `/carousel <name>` | A 6–8 slide Instagram carousel from the script |

### Maintain

| Command | What it does |
|---|---|
| `/setup` | Machine check and install (only you can start it) |
| `/motion-refs` | Turns saved reference shots into technique cards (only you can start it) |

<details>
<summary><b>Supporting skills the pipelines use</b></summary>

<br>

| Skill | Covers |
|---|---|
| `motion-design` | Timing, easing and choreography |
| `remotion-bits` | Camera moves and 3D worlds |
| `remocn` | Transitions, backgrounds and text reveals |
| `frontend-design` | Taste, only where the brand leaves a choice open |
| `remotion-*` | Remotion how-tos; installed by `/setup` and not tracked in git |

Sources, licenses and local changes: [`SKILLS.md`](SKILLS.md).

</details>

---

## Writing a script

`script.md` is the source of truth for **what you say** and **what the viewer must understand**. Start from a template: [reel](templates/script-reel.md) · [tutorial](templates/script-tutorial.md) · [project demo](templates/script-project-demo.md). For an editing prompt, use [`templates/editing-prompt.md`](templates/editing-prompt.md).

```text
[00:00–00:04 | SPLIT | HOOK]
HOOK TEXT: 100 people on Zoom. / Why doesn't your **wifi die**?
HOOK VISUAL: a 100-tile call grid, wifi icon at full bars

`[B01 | 00:00–00:05 | SPLIT]` · "A hundred people join **one** call. //" → the grid fills tile by tile
`[B02 | 00:05–00:11 | FULL]`  · "Your laptop / does **not** talk to all of them." → 99 lines, then they vanish
```

This sample shows the format only. The line a cue points to can be shown in a better way than you suggested, but spoken lines, facts and code are never changed.

### Layout states

Every beat is in exactly one of three states, chosen for what it needs to explain.

```text
      HEAD                 FULL                 SPLIT
  ┌───────────┐        ┌───────────┐        ┌───────────┐
  │           │        │  ┌─────┐  │        │  graphic  │
  │    you    │        │  │     │  │        │   card    │
  │  (full    │        │  │graph│  │        ├───────────┤
  │   frame)  │        │  │ -ic │  │        │    you    │
  │  captions │        │  └─────┘  │        │  (docked) │
  └───────────┘        └───────────┘        └───────────┘
  story, reactions     flows, code, data    a simple graphic
                       (your voice goes on)  + your delivery
```

FULL is a world or a scene laid out for the tall frame ([`BoxLayout`](components/specs/BoxLayout.md)), never a square scaled up. Build details: [`components/specs/layout-states.md`](components/specs/layout-states.md).

<details>
<summary><b>Teleprompter marks</b></summary>

<br>

| Mark | Meaning | What happens in the edit |
|---|---|---|
| `**word**` | Power word | Highlighted in the captions |
| `/` | Short breath | Normal pause tightening |
| `//` | Beat before a reveal | The pause is kept |

Marks never appear in captions.

</details>

<details>
<summary><b>What the agent may and may not change</b></summary>

<br>

| May change | May **not** change |
|---|---|
| How a cue is visualized | Spoken lines (no cutting or rewording) |
| Animation style and reveal order | Facts or code on screen |
| Layout state and where it switches | `brand.md` |
| Extra graphics, emphasis, sound effects, zooms | The length limit, or what a cue must explain |

When rules conflict: `brand.md` → hard rules → your cue's intent → the agent's creative take → skill defaults.

</details>

---

## The first four seconds

Many viewers see a reel **with the sound off**, so every 9:16 reel has a hook that works muted. The rules live in one file, [`pipeline/hook.md`](pipeline/hook.md).

```mermaid
flowchart LR
    A["0.0 s<br/>Headline already on screen<br/>SPLIT, no captions"] --> B["3.0–4.0 s<br/>Optional single<br/>headline swap"]
    B --> C["4.0–5.2 s<br/>Headline leaves"]
    C --> D["Captions start<br/>at the current word"]
```

- **Clear at one muted glance:** what the video explains and why it matters, in the fewest words that stay complete. No hard word limit.
- It **promises** (a question or stakes) rather than naming a topic.
- The graphic shows the problem.
- Subtitle files still contain every spoken line.
- Headlines and captions stay inside a box that clears the Instagram and YouTube interfaces: **x 65–888, y 288–1248** on 1080×1920, with a narrower right edge (x 853) below y 1152. It comes from the platforms' ad guides.

<details>
<summary><b>Run the Mute test</b></summary>

<br>

Write `work/config/hook.json`:

```json
{"lines": ["100 people on Zoom.", "Why doesn't your wifi die?"], "end_s": 4.0}
```

Render the first 5 seconds, then from the project's `work/` folder:

```bash
gpu-run vt-python <toolkit>/tools/qa/mute_test.py <video> --config config/hook.json
```

It writes a silent clip, four stills and a report. A visual QA pass of the stills follows. Run it as a heavy job.

</details>

---

## House numbers

The values every video follows. The authoritative copy is in [`CLAUDE.md`](CLAUDE.md#house-numbers); if this table ever disagrees, `CLAUDE.md` wins.

| Setting | Value |
|---|---|
| Reel length | 2:59 or less (or your prompt's limit) |
| Opener | Hook first; no greeting. A series then says its tag |
| Pauses | 0.2–0.3 s; `//` beats 0.4–0.5 s |
| Close | One-line recap, then the sign-off |
| Pace | About 160 words a minute |
| Loudness | −16 ± 0.5 LUFS, true peak ≤ −1.5 dBTP |
| Music | Instrumental, 20 dB under the voice (fails under 15 dB) |

**Quality bar:** every jump cut hidden · one light grade · spring or ease motion only, never linear · 5% safe margins · visuals triggered by spoken words, not fixed times · no screenshot still for more than 3 s · your face never covered or stretched · captions always readable.

---

## Components, brands and icons

### Four brands

| No. | Name | Look | Pick it when |
|---|---|---|---|
| [1](brands/brand-1.md) | Notebook | Light, off-white, orange | Default |
| [2](brands/brand-2.md) | Terminal | Dark; green interface, amber focus | Your prompt or script says `2` |
| [3](brands/brand-3.md) | Slate | Mild dark, cyan only | Your prompt or script says `3` |
| [4](brands/brand-4.md) | Crimson | Dark crimson; red-room hook and punches | Your prompt or script says `4` |

Add `**Brand:** 2` to the prompt and script, and set `REMOTION_BRAND=2` in the project's `work/remotion/.env`. One component serves every brand through theme tokens. Contact sheets: `docs/brands/`. Shared rules: [`brand.md`](brand.md).

### Worlds

A **world** is one stage that a whole section of a video lives on, with the camera moving across it.

| World | Good for |
|---|---|
| `SystemCanvas` | System design and architecture |
| `CodeMorph` | Code, before and after |
| `DataStructureCanvas` | Data structures and algorithms |
| `SequenceWorld` | Sign-in flows, webhooks, payments |
| `StageStack` | A phone action on top, what happens behind it below |
| `ArticleWall` | News and commentary |
| `MapWorld` | Places and distances |

See [`components/worlds.md`](components/worlds.md) and [`pipeline/visual-grammar.md`](pipeline/visual-grammar.md).

<details>
<summary><b>Find and reuse a component</b></summary>

<br>

Read in this order to keep the agent's context small:

1. `brand.md` and the active brand file
2. [`components/worlds.md`](components/worlds.md)
3. [`components/index.md`](components/index.md), grouped by what you want to show (✓ means saved code exists)
4. One row at a time from the full table: `grep -i '^| \[<Name>\]' components/index-full.md`
5. Only the specs in `components/specs/` that you will use

Import a ✓ component as `shared/<Name>/<Name>` and set its props. Extend with a new prop before writing new code. After a successful final render, save new or extended components back with a preview, in the same commit ([rules](components/code/README.md)).

</details>

<details>
<summary><b>Icons and logos</b></summary>

<br>

- Check first: `grep -i '<brand>' icons/icons.md` (never open the whole table).
- Reuse a listed file. Otherwise download the **official** one into `icons/logos/` and add its source, license and date.
- Official logos keep their colors and shapes. A styled word never stands in for a real logo.
- In Remotion: `staticFile('icons/logos/<file>')`.

</details>

---

## Deliverables

<table>
<tr><th>Reel (2:59 or less)</th><th>Long-form (over 3:00)</th></tr>
<tr valign="top"><td>

**9:16 only**

- Main video, 1080×1920
- Subtitles
- One trailer, only if asked
- Cover + ChatGPT kit
- Social copy (JSON)
- Carousel, only if asked

</td><td>

**16:9 and 9:16**

- Main video
- One trailer in both shapes, only if asked
- Subtitles for each
- Thumbnails + ChatGPT kit
- Social copy (JSON)

</td></tr>
</table>

Everything final goes in `projects/<name>/out/`.

<details>
<summary><b>A review checklist you can copy before posting</b></summary>

<br>

```markdown
- [ ] Watched the first 5 seconds muted: the promise is clear
- [ ] No caption or headline hidden under the platform interface
- [ ] My face is never covered or stretched
- [ ] No script line is missing
- [ ] Subtitles match what I say
- [ ] Final QA passed on this exact render
- [ ] YouTube Shorts thumbnail frame set by hand
```

</details>

---

## Hindi twin

A Hindi version of a delivered English reel, made from the **same composition**: same graphics, same English on-screen text, same sound design. Only the voice, face footage, cue timing and captions change. Captions are romanized Hindi made by tools.

It ships video and subtitles, plus a trailer and its subtitles if the English video has one (plus new covers if the Hindi version uses a different brand). A gate refuses to start unless the English final is approved and passed QA. Under autopilot, H1 (cut and captions) runs before the approval (`tools/twin/gate.py --h1`); the driver asks for your final approval before H2. Details: [`pipeline/hindi-twin.md`](pipeline/hindi-twin.md).

```mermaid
flowchart LR
    EN[("English project<br/>composition, captures, sound")] --> GATE{"tools/twin/gate.py<br/>English final approved<br/>+ QA passed?"}
    HI[("raw/ Hindi recording<br/>+ Hindi script")] --> H1
    GATE -- "--h1: H1 may start early" --> H1["H1 · clean, transcribe,<br/>cut, romanized captions"]
    H1 --> RC{{"rough-cut gate<br/>--romanized"}}
    RC --> FA{{"final approval<br/>of the English video"}}
    FA --> H2["H2 · map English cues to Hindi words<br/>plate timeline, render, QA"]
    H2 --> OUT[("out/name-hindi_9x16.mp4 + .srt")]
```

---

## Quality checks

```mermaid
flowchart TD
    subgraph CHEAP["1 · Scripts first (no model)"]
      V["vt_validate.py<br/>layout, stage gates, SRT, specs"]
      CC["check_cut.py<br/>picture, voice, EDL lengths"]
      FC["fill_check.py + layout QA<br/>empty FULL beats, overlaps"]
      AV["av_sync.py<br/>lip sync at many points"]
      LU["loudness<br/>−16 LUFS, −1.5 dBTP"]
      VM["voice_over_music.py<br/>music 20 dB under, clarity"]
    end
    subgraph INSPECT["2 · video-inspect (local, GPU)"]
      direction LR
      I1["scenes"] --> I2["keyframes + caption band"] --> I3["Whisper · OCR · face"] --> I4["flags"] --> I5["VLM hint<br/>flagged scenes only"]
    end
    subgraph EYES["3 · Eyes (Opus)"]
      VQ["vision-qa subagent<br/>contact sheets, flagged frames, keyframes"]
    end
    CHEAP --> INSPECT --> EYES --> R{"Pass?"}
    R -- no --> FIX["Fix, re-render only the dirty segments"] --> CHEAP
    R -- yes --> OK(["final=approved, record-final-qa pass"])
```

Flags and VLM hints are **leads, not verdicts**. `vision-qa` decides. Stage sessions never open made images themselves: a hook sends them to `vision-qa`, whose context is thrown away after its text report.

| Check | Tool or guide |
|---|---|
| Project layout, stage gates, subtitles, render specs | `tools/validate/vt_validate.py` |
| Scenes, flags, on-screen text, captions, face | [`pipeline/video-inspect.md`](pipeline/video-inspect.md) |
| The muted first 5 seconds (reels) | `tools/qa/mute_test.py` |
| Audio against picture sync | `tools/qa/av_sync.py` (every deliverable, at the end of Deliver) |
| Rough cut against the script | `tools/qa/script_match.py` |
| Voice over music | `tools/qa/voice_over_music.py` |
| Motion across transitions | `tools/motion/motion_strip.py` |
| Empty-looking FULL beats | `tools/qa/fill_check.py` |

> [!TIP]
> Cheap deterministic checks run first. The stronger model is saved for judging images, which a script can't do.

> [!WARNING]
> Final QA is always run fresh on the current render. Cached inspection results are refused, and a cache hit never counts as approval.

---

## Models, delegation and GPU

<details>
<summary><b>Which model does what</b></summary>

<br>

| Tier | Used for |
|---|---|
| Production (Sonnet) | Everyday work: most pipeline steps |
| Creative (Opus) | Storyboard, motion review, and all visual QA, through the `creative-director` and `vision-qa` subagents |
| Worker (Haiku) | Last resort for boilerplate only |

```mermaid
flowchart LR
    subgraph MAIN["Main session: Sonnet"]
      S["script checks, cuts, scenes,<br/>configs, batches, fixes"]
    end
    subgraph OPUS["Subagents: Opus"]
      CD["creative-director<br/>storyboard, motion review"]
      VQ["vision-qa<br/>every look at an image"]
    end
    subgraph CHAIN["Boilerplate chain, multi-file only"]
      direction LR
      CO["Copilot"] --> CX["Codex"] --> CU["cursor-agent"] --> HK["Haiku"]
    end
    S -- "creative checkpoints" --> CD
    S -- "stills, sheets, frames" --> VQ
    S -- "final-spec boilerplate" --> CHAIN
    S -- "heavy jobs" --> BJ["batch.sh<br/>no model at all"]
```

Model IDs are set in [`config/model-routing.json`](config/model-routing.json); policy is in [`pipeline/model-routing.md`](pipeline/model-routing.md).

</details>

<details>
<summary><b>Delegation and heavy jobs</b></summary>

<br>

- Single commands are run directly.
- Only multi-file boilerplate with a final spec is delegated, in this order: Copilot → Codex → cursor-agent → Haiku. Results are verified.
- **Never delegated:** the script, cuts, storyboard, layout, sound map, brand, final visuals, render settings or QA.
- Heavy jobs (voice cleaning, renders, Whisper, final encodes, inspection, installs) run in the background through `tools/jobs/batch.sh`, in lanes; the first failure stops new starts.

**Heavy jobs run in lanes** (`tools/jobs/batch.sh`). Each batch line is `id | timeout | output | lane[,after=…][,mem=…] | command`. A job starts when its lane has a free slot and its `after` jobs are done.

```mermaid
flowchart LR
    subgraph GPU_L["gpu lane · 1 slot"]
      R["01-render"] --> I["05-inspect"] --> MU["07-music check"]
    end
    subgraph CPU_L["cpu lane · several slots"]
      SRT["02-srt"]
      FILL["04-fill check"]
      COV["03-covers<br/>stills on swangle"]
    end
    subgraph NET_L["net lane · 2 slots"]
      CAP["capture sources"]
    end
    R -. "after=01-render" .-> FILL
```

**GPU or CPU?** Same-output jobs go through `tools/jobs/gpu_or_cpu.sh`:

```mermaid
flowchart TD
    J["Whisper · OCR / inspect · voice cleaning<br/>CTC · music checks"] --> W{"≥ 2 GB free on the GPU<br/>within 10 min?"}
    W -- yes --> G["run on the GPU"]
    G --> E{"CUDA error or OOM?"}
    E -- no --> OK(["done"])
    E -- yes --> C
    W -- no --> C["run again on the CPU<br/>VT_DEVICE=cpu"]
    C --> F(["done, flagged:<br/>CPU FALLBACK in log + summary"])
    RN["Remotion renders, encodes"] --> GO["GPU only, never the CPU"]
```

Measured on the same machine: Whisper gives identical words (2.75× slower on the CPU), OCR identical text, CTC identical output.

More: [`pipeline/delegation.md`](pipeline/delegation.md).

</details>

<details>
<summary><b>GPU rules</b></summary>

<br>

- Prefix GPU work with `gpu-run`, and check first that the card and CUDA are visible.
- **Never fall back to the CPU silently.** Same-output jobs may fall back through `gpu_or_cpu.sh`, logged and flagged; renders and encodes never.
- If the GPU is busy with a heavy job, small side work such as stills may run on the CPU (`--gl=swangle`), and is reported.

More: [`pipeline/gpu.md`](pipeline/gpu.md).

</details>

---

## Project memory

Sessions don't remember each other, so the project folder does.

| File | Holds |
|---|---|
| `log.md` | Prompts, changes, decisions, handoffs, approvals and token use. It wins any conflict |
| `project-state.json` | A machine-readable copy of stage and approvals |
| `work/prompts/` | The full text of each prompt |

<details>
<summary><b>Automatic hooks (<code>.claude/settings.json</code>)</b></summary>

<br>

```mermaid
sequenceDiagram
    participant U as You / autopilot
    participant CC as Claude Code
    participant H as Hooks (tools/hooks)
    participant L as projects/name/log.md
    CC->>H: SessionStart → session_brief.py
    H-->>CC: project state, approvals, latest handoff
    U->>CC: prompt
    CC->>H: UserPromptSubmit → log_prompt.sh, context_guard.py
    H->>L: prompt saved, entry opened
    CC->>H: PreToolUse Read → read_guard.py
    H-->>CC: blocks reading raw/, whole lookup tables, binaries,<br/>made images in the main session
    CC->>H: PostToolUse → context_guard.py
    H-->>CC: warn at 200k, hand off at 300k<br/>(autopilot: 160k / 200k, then CONTINUE)
    CC->>H: Stop → log_tokens.sh
    H->>L: time, tokens, cost for this turn
```

| When | Script | Does |
|---|---|---|
| A session starts | `tools/hooks/session_brief.py` | Shows the current project's state and latest handoff |
| You send a prompt | `tools/hooks/log_prompt.sh` | Saves the prompt and opens a log entry |
| Before a file is read | `tools/hooks/read_guard.py` | Blocks reading `raw/` (probe it with ffprobe) and any write to it, whole lookup tables, binary media, and images from `work/` or `out/` in the main session (subagents may) |
| After each tool call, and on a prompt | `tools/hooks/context_guard.py` | Warns at 200k context and calls the handoff at 300k; autopilot runs at 160k / 200k with `CONTINUE` |
| A turn ends | `tools/hooks/log_tokens.sh` | Adds time and token use |

Contract and format: [`pipeline/project-log.md`](pipeline/project-log.md). To total token use:

```bash
vt-python tools/vt_log.py summary projects/<name>/log.md
```

</details>

---

## Tool reference

Run Python tools with `vt-python`. Per-video settings go in `work/config/`; tools are never copied into a project.

<details>
<summary><b>Project and validation</b></summary>

<br>

| Tool | Purpose |
|---|---|
| `tools/autopilot.py` | Runs a whole edit unattended ([Run a whole edit](#run-a-whole-edit)) |
| `tools/project_state.py` | Stage, approvals, handoff sync |
| `tools/validate/vt_validate.py` | Layout, stage gates, subtitles, render and loudness checks |
| `tools/script_beats.py` | Reads beat tags from a script |
| `tools/script_marks.py` | Reads teleprompter marks |
| `tools/teleprompter.py` | Writes the text you read on camera |
| `tools/scaffold_remotion.py` | Creates a project's Remotion folder, linked to the shared libraries; adds `src/lib/cues.ts` and `src/lib/HeadVideo.tsx` (the talking head at the cut's speed `k`) |

</details>

<details>
<summary><b>Audio, cutting and captions</b></summary>

<br>

| Tool | Purpose |
|---|---|
| `tools/voice_preflight.py` | Quick readiness check for the voice cleaner |
| `tools/clean_audio.py` | Voice cleaning |
| `tools/cut/` | Builds the edit list, adjusts edges, renders the cut |
| `tools/captions/` | Transcription, alignment, caption timeline, subtitles, named cues (`resolve_cues.py`; `--ensure` before renders) |
| `tools/music/` | Track library, selection, audition, final mix bookkeeping |
| `tools/sound/` | Sound effect kit and music bed |

</details>

<details>
<summary><b>Composition, QA and extras</b></summary>

<br>

| Tool | Purpose |
|---|---|
| `tools/compose/` | Face tracking, sound effect export, mixing |
| `tools/worlds/` | Prepares code highlights and article captures |
| `tools/capture_sources.mjs` | Captures the sources in a script; checks each quote is on the page, tries the `backup:` on a miss or a partial match, then a Wayback snapshot when the page is blocked or gone |
| `tools/fetch_source.py` | Downloads a source file into the project's `work/captures/downloads/` only (allowed in headless stages; `curl` is not) |
| `tools/capture_pdf.py` | PDF sources: finds the quote on any page and crops its paragraph (needs `poppler-utils`) |
| `tools/motion/` | Motion tests and motion strips |
| `tools/video_inspect/` | Video inspection (renamed from tools/inspect, which shadowed Python's `inspect` module) |
| `tools/qa/` | Sync, loudness, clarity, mute and fill checks; `script_match.py` (rough cut vs script); `av_sync.py` (contrast-normalised picture match) |
| `tools/thumbnail/` | Thumbnail mask helper |
| `tools/twin/` | The Hindi twin steps |
| `tools/motion_refs/` | Reference shot processing |

</details>

<details>
<summary><b>Jobs, caching and accounting</b></summary>

<br>

| Tool | Purpose |
|---|---|
| `tools/jobs/batch.sh` | Runs heavy jobs in lanes (`gpu`, `enc`, `cpu`, `net`) with `after=` dependencies and status files |
| `tools/jobs/gpu_or_cpu.sh` | Runs a same-output job on the GPU, or on the CPU when the GPU is busy, out of memory or broken (flagged) |
| `tools/job_report.py` | Summarizes job status |
| `tools/asset_cache.py` | Reuses probe and preprocessing results when inputs match |
| `tools/inspect_cache.py` | Reuses inspection reports between drafts (never for final QA) |
| `tools/vt_log.py` | Totals and compares token use |
| `tools/model_verify.py` | Validates model routing |
| `tools/path_safety.py` | Safe path and JSON helpers |

</details>

---

## Repository map

```text
video-toolkit/
├── CLAUDE.md          standing rules and House numbers
├── brand.md, brands/  visual identity
├── pipeline/          one guide per step
├── templates/         script and prompt templates
├── series/            rules for each playlist
├── components/        specs, approved Remotion code, worlds
├── icons/             official logos with sources and licenses
├── music/             track index and licenses (audio not in git)
├── motion-refs/       reference shots and technique cards
├── languages/         language data for the Hindi twin
├── config/            model routing and music settings
├── tools/             deterministic Python, JS and shell tools
├── tests/             unit tests
├── docs/              lessons learned and engineering notes
├── .claude/           skills, subagents, settings and hooks
└── projects/          your videos (local only, gitignored)
```

---

## Documentation index

<details>
<summary><b>All pipeline guides</b></summary>

<br>

| Area | Guides |
|---|---|
| Process | [stages](pipeline/stages.md) · [context handoffs](pipeline/context-handoffs.md) · [project log](pipeline/project-log.md) · [instruction hierarchy](pipeline/instruction-hierarchy.md) |
| Prep | [probe and trim](pipeline/probe-and-trim.md) · [voice cleaning](pipeline/voice-cleaning.md) · [cleaner internals](pipeline/clean-audio.md) · [cleaner evaluation](pipeline/audio-cleaner-evaluation.md) · [transcribe](pipeline/transcribe.md) · [adaptive transcription (experimental)](pipeline/transcribe-adaptive.md) · [web capture](pipeline/web-capture.md) |
| Cut | [take selection](pipeline/take-selection.md) · [music](pipeline/music.md) |
| Compose | [hook](pipeline/hook.md) · [composition](pipeline/composition.md) · [motion](pipeline/motion.md) · [visual grammar](pipeline/visual-grammar.md) · [sound](pipeline/sound.md) · [render](pipeline/render.md) |
| Deliver | [subtitles](pipeline/subtitles.md) · [trailer](pipeline/trailer.md) · [QA](pipeline/qa.md) · [video inspect](pipeline/video-inspect.md) · [thumbnail](pipeline/thumbnail.md) · [social copy](pipeline/social-copy.md) · [carousel](pipeline/carousel.md) · [Hindi twin](pipeline/hindi-twin.md) |
| Running the agent | [model routing](pipeline/model-routing.md) · [delegation](pipeline/delegation.md) · [job results](pipeline/job-results.md) · [escalation](pipeline/escalation.md) · [GPU](pipeline/gpu.md) · [token budget](pipeline/token-budget.md) |

</details>

Also: [`setup.md`](setup.md) · [`SKILLS.md`](SKILLS.md) · [`docs/lessons.md`](docs/lessons.md) · [optimization report](docs/optimization/final-report.md)

---

## Development

### Run the checks CI runs

```bash
python3 -m compileall -q tools tests
python3 tools/model_verify.py --validate-only
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs these on pull requests and on pushes to `main` and two older optimization branches, with Python 3.12 and FFmpeg. Some tests are skipped where an optional tool is missing. See also [branch protection notes](.github/BRANCH_PROTECTION.md).

### Ground rules for changes

- Video-specific code stays in `projects/<name>/work/`, never in the toolkit.
- Each rule has one home; other files link to it. A [doc lint test](tests/test_doc_lint.py) checks paths, size limits and some drift.
- When a video teaches something, add a one-line rule to that guide's "Gotchas" and the story to `docs/lessons.md`.
- Never commit secrets. Keys load from `.env` and are never printed or logged.

---

## Troubleshooting

Open the symptom you see.

<details>
<summary><b><code>vt-python</code> is not found</b></summary>

<br>

Check the environment and that `~/bin` is on your `PATH` ([`setup.md`](setup.md)).

</details>

<details>
<summary><b>Whisper fails, or CUDA is missing</b></summary>

<br>

Run `gpu-run nvidia-smi`, then confirm that `torch.cuda.is_available()` is `True` inside the environment. Jobs run through `gpu_or_cpu.sh` keep going on the CPU (flagged in `work/logs/cpu-fallback.log`), but fix the cause: renders need the GPU.

</details>

<details>
<summary><b>The voice gate blocks Prep</b></summary>

<br>

Run `vt-python tools/voice_preflight.py` and follow the `fix:` command under each `FAIL` line.

</details>

<details>
<summary><b>A stage check fails</b></summary>

<br>

Run `vt-python tools/validate/vt_validate.py projects/<name>` and supply the artifacts it lists.

</details>

<details>
<summary><b>The inspection cache misses</b></summary>

<br>

An input changed. For final QA, a miss is expected.

</details>

<details>
<summary><b>Remotion can't find icons or shared components</b></summary>

<br>

Check the `public/icons` and `src/shared` links in the project's `work/remotion/` ([`pipeline/composition.md`](pipeline/composition.md)).

</details>

<details>
<summary><b>The headline component throws an error</b></summary>

<br>

The error names the constraint that failed, with numbers: `height:` (the box's height cap holds too few lines at 52 px: shorten the headline or give it a taller zone) or `width:` (the widest line is too wide). It asks for a shorter accent phrase only when the words fit without the accent.

</details>

<details>
<summary><b>The Mute test says captions are visible during the hook</b></summary>

<br>

Pass the hook's frame range to your captions' `hideRanges`. The text reader also sees words inside the graphic, so keep graphic labels different from the words being spoken.

</details>

<details>
<summary><b>The autopilot stopped at a usage limit, or the terminal closed</b></summary>

<br>

A usage limit is not a stop: the driver sleeps until the reset and resumes (see `work/autopilot/log.txt`). If the driver itself is gone, run the same command again; it resumes at the pending step. Use `--detach` so closing the terminal doesn't kill it.

</details>

<details>
<summary><b><code>cue(): "B10.send" is not in cue_frames.json</code>, or <code>cue_frames.json is stale</code></b></summary>

<br>

A cue was added to `cues.json` after the last timeline step. From `work/remotion/`: `vt-python ../../../../tools/captions/resolve_cues.py --src src`. Renders and motion tests do this themselves. For a Hindi twin, run `tools/twin/map_cues.py` from the twin's `work/` instead.

</details>

<details>
<summary><b>The rough-cut gate fails a line you read correctly</b></summary>

<br>

Open `work/autopilot/script_match.json` and find the line's score. Numbers, years and names such as `Curve25519` already match in any spelling; a real slip is yours to approve with `ok`.

</details>

<details>
<summary><b><code>import numpy</code> fails in a <code>tools/</code> script</b></summary>

<br>

An old checkout still has a tools/inspect folder, which shadows Python's `inspect` module. Pull: the package is now `tools/video_inspect/`.

</details>

<details>
<summary><b>Token use is missing or doubled in <code>log.md</code></b></summary>

<br>

Check `work/logs/hooks.log`. `PROJLOG_INCREMENTAL=0` forces a full rescan. For doubled counts, delete that session's file in `.hook-state/checkpoints/` once, then report the problem.

</details>

---

## FAQ

<details>
<summary><b>Does it post my videos?</b></summary>

<br>

No. It prepares files and ready-to-paste text. You upload them.

</details>

<details>
<summary><b>Does CI render videos?</b></summary>

<br>

No. CI tests the toolkit's code and config. Rendering happens on your machine.

</details>

<details>
<summary><b>Which languages are supported?</b></summary>

<br>

English productions, plus a Hindi twin of a delivered English reel.

</details>

<details>
<summary><b>Will the agent change my script to fit the time limit?</b></summary>

<br>

Only as a last resort. It removes retakes and dead pauses, then speeds up just enough for 160 wpm and the length limit (end card included), never above your cap (default 1.3x). If that isn't enough, it cuts whole lines, fewest first (never the hook, series tag, recap or sign-off), and flags each one. It never rewords a line.

</details>

<details>
<summary><b>Who chooses the music?</b></summary>

<br>

You do. Tools measure and enforce the mix. A track needs proof of a license that covers your platforms.

</details>

---

<div align="center">

[Back to top](#video-toolkit) · [Standing rules](CLAUDE.md) · [Setup](setup.md)

</div>
