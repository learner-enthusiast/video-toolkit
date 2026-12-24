#!/usr/bin/env python3
"""Scaffold work/remotion from templates/remotion-starter."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import textwrap

TOOLKIT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REMOTION_VERSION_FILE = os.path.join(TOOLKIT, "components", "code", "REMOTION_VERSION")
DEFAULT_VERSION = "4.0.541"
BRANDS = (1, 2, 3, 4)
# three is the camera maths of the vendored Scene3D (components/code/vendor/remotion-bits).
THREE_VERSION = "0.182.0"
# Official Remotion motion packages every project gets (pipeline/motion.md), pinned to REMOTION_VERSION.
# @remotion/sfx is deliberately left out: it links remote clips, and pipeline/sound.md uses our own kit.
MOTION_PACKAGES = ("paths", "transitions", "motion-blur", "shapes", "noise", "layout-utils")
# --maps only (a map world in the storyboard): MapWorld's libraries. maplibre-gl 5.x bundles its worker,
# so a render needs no CDN worker script (6.x would).
MAP_PACKAGES = {"maplibre-gl": "5.24.1", "@turf/turf": "7.4.0", "h3-js": "4.5.0"}
# --code only (CodeMorph or DataStructureCanvas in the storyboard): Code Hike (MIT), pinned.
CODE_PACKAGES = {"codehike": "1.1.0"}
# --lottie only (LottieClip in the storyboard): @remotion/lottie at REMOTION_VERSION and its peer, pinned.
LOTTIE_WEB_VERSION = "5.13.0"
# --stickman only (StickFigure in the storyboard): the downloaded engine (skills-remote.json), copied to src/stickman.
STICK_ENGINE = os.path.join(TOOLKIT, ".claude", "skills", "stickman-video", "assets", "engine")
STICK_ONLY = ("src/shared/StickFigure", "src/shared/LoopRing")
# Shared code that needs a flag's packages. Without the flag tsc skips it (a scene that imports it is still checked),
# so list every shared folder that imports a skipped one too.
MAP_ONLY = ("src/shared/MapWorld", "src/shared/MapView")
CODE_ONLY = ("src/shared/worlds/CodeMorph", "src/shared/worlds/DataStructureCanvas", "src/shared/_preview/code")
# Shared code on the downloaded ink strokes (skills-remote.json): skipped by tsc until they are fetched.
INK_ENGINE = os.path.join(TOOLKIT, "components", "code", "vendor", "agent-shuriken", "InkPrimitives.tsx")
INK_ONLY = ("src/shared/RoughPaper", "src/shared/HandMark", "src/shared/_preview")


def remotion_version() -> str:
    try:
        with open(REMOTION_VERSION_FILE) as f:
            return f.read().strip() or DEFAULT_VERSION
    except OSError:
        return DEFAULT_VERSION


def write(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)


def safe_symlink(target: str, link: str) -> None:
    if os.path.lexists(link):
        if os.path.islink(link):
            if os.path.realpath(link) == os.path.realpath(target):
                return
            os.remove(link)
        else:
            raise SystemExit(f"refusing to replace non-symlink {link}")
    os.symlink(target, link)


def scaffold(project: str, aspect: str, force: bool = False, brand: int = 1, maps: bool = False, work: str = "work",
             code: bool = False, lottie: bool = False, stickman: bool = False, mascot: bool = True) -> str:
    if brand not in BRANDS:
        raise SystemExit(f"unknown brand {brand!r}: use 1, 2, 3 or 4")
    if stickman and not os.path.isdir(STICK_ENGINE):
        raise SystemExit("stick engine not downloaded: run vt-python tools/fetch_remote_skills.py stickman-video")
    remotion = os.path.join(project, work, "remotion")
    if os.path.isdir(remotion) and os.listdir(remotion) and not force:
        raise SystemExit(f"refusing to overwrite non-empty {remotion}")
    os.makedirs(remotion, exist_ok=True)
    rv = remotion_version()
    w, h = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    pkg = {
        "name": "video-remotion",
        "private": True,
        "scripts": {
            "start": "remotion studio",
            "build": "remotion bundle",
            "render": "remotion render",
        },
        "dependencies": {
            "remotion": rv,
            "@remotion/cli": rv,
            "@remotion/google-fonts": rv,
            **{f"@remotion/{name}": rv for name in MOTION_PACKAGES},
            "react": "^18.3.1",
            "react-dom": "^18.3.1",
            "simple-icons": "^14.0.0",
            "three": THREE_VERSION,
        },
        "devDependencies": {
            "@types/react": "^18.3.32",
            "@types/three": THREE_VERSION,
            "typescript": "^5.9.3",
        },
    }
    if maps:
        pkg["dependencies"].update(MAP_PACKAGES)
    if code:
        pkg["dependencies"].update(CODE_PACKAGES)
    if lottie:
        pkg["dependencies"].update({"@remotion/lottie": rv, "lottie-web": LOTTIE_WEB_VERSION})
    write(os.path.join(remotion, "package.json"), json.dumps(pkg, indent=2) + "\n")
    # the video's brand (brand.md): change it only here
    # ProgressMascot is on by default in reels (components/specs/ProgressMascot.md)
    reel = aspect == "9:16"
    off = "REMOTION_MASCOT=off\n" if reel and not mascot else ""
    write(os.path.join(remotion, ".env"), f"REMOTION_BRAND={brand}\n{off}")
    # concurrency: remotion_concurrency from config/machine.json (tools/jobs/machine_probe.py), else 3
    conc = 3
    try:
        with open(os.environ.get("MACHINE_JSON") or os.path.join(TOOLKIT, "config", "machine.json")) as f:
            conc = int(json.load(f).get("remotion_concurrency", 3))
    except (OSError, ValueError, TypeError):
        pass
    write(
        os.path.join(remotion, "remotion.config.ts"),
        textwrap.dedent(
            """\
            import {Config} from '@remotion/cli/config';

            Config.setVideoImageFormat('jpeg');
            Config.setOverwriteOutput(true);
            Config.setConcurrency(CONCURRENCY);
            Config.overrideWebpackConfig((c) => ({
              ...c,
              resolve: {...c.resolve, symlinks: false},
            }));
            """.replace("CONCURRENCY", str(conc))
        ),
    )
    exclude = [*([] if maps else MAP_ONLY), *([] if code else CODE_ONLY),
               *([] if stickman else STICK_ONLY),
               *([] if os.path.exists(INK_ENGINE) else INK_ONLY)]
    write(
        os.path.join(remotion, "tsconfig.json"),
        textwrap.dedent(
            """\
            {
              "compilerOptions": {
                "target": "ES2022",
                "module": "ES2022",
                "jsx": "react-jsx",
                "strict": true,
                "moduleResolution": "bundler",
                "preserveSymlinks": true,
                "esModuleInterop": true,
                "skipLibCheck": true,
                "resolveJsonModule": true,
                "lib": ["ES2022", "DOM"]
              },
              "include": ["src"],
              "exclude": EXCLUDE
            }
            """
        ).replace("EXCLUDE", json.dumps(exclude)),
    )
    pub = os.path.join(remotion, "public")
    src = os.path.join(remotion, "src")
    os.makedirs(os.path.join(pub, "data"), exist_ok=True)
    os.makedirs(os.path.join(src, "lib"), exist_ok=True)
    safe_symlink(os.path.abspath(os.path.join(TOOLKIT, "icons")), os.path.join(pub, "icons"))
    safe_symlink(
        os.path.abspath(os.path.join(TOOLKIT, "components", "code")),
        os.path.join(src, "shared"),
    )
    if stickman:
        shutil.copytree(STICK_ENGINE, os.path.join(src, "stickman"), dirs_exist_ok=True)
    write(
        os.path.join(src, "theme.ts"),
        f"// Fill from brand.md\nexport const FPS = 30;\nexport const WIDTH = {w};\nexport const HEIGHT = {h};\n",
    )
    write(
        os.path.join(src, "lib", "layout.ts"),
        textwrap.dedent(
            f"""\
            /** Rect helpers for HEAD / FULL / SPLIT — see components/specs/layout-states.md */
            export const CANVAS = {{ width: {w}, height: {h} }};
            export const SAFE = 0.05;
            export type LayoutState = 'HEAD' | 'FULL' | 'SPLIT';
            """
        ),
    )
    root = textwrap.dedent(
            """\
            import React from 'react';
            import {Composition} from 'remotion';
            import {FPS, HEIGHT, WIDTH} from './theme';

            const Placeholder: React.FC = () => null;

            export const RemotionRoot: React.FC = () => (
              <Composition
                id="Main"
                component={Placeholder}
                durationInFrames={30 * FPS}
                fps={FPS}
                width={WIDTH}
                height={HEIGHT}
              />
            );
            """
        )
    if reel:
        root = root.replace(
            "import {FPS, HEIGHT, WIDTH} from './theme';\n",
            "import {FPS, HEIGHT, WIDTH} from './theme';\n"
            "import {withMascot} from './shared/ProgressMascot/ProgressMascot';\n",
        ).replace(
            "const Placeholder: React.FC = () => null;\n",
            "const Placeholder: React.FC = () => null;\n"
            "// Keep the wrapper on every 9:16 video composition (components/specs/ProgressMascot.md).\n"
            "const Video = withMascot(Placeholder);\n",
        ).replace("component={Placeholder}", "component={Video}")
    write(os.path.join(src, "Root.tsx"), root)
    write(
        os.path.join(src, "index.ts"),
        "import { registerRoot } from 'remotion';\nimport { RemotionRoot } from './Root';\n\nregisterRoot(RemotionRoot);\n",
    )
    # Named cues: the library, an empty cue list and its (empty) resolved frames.
    with open(os.path.join(TOOLKIT, "templates", "remotion", "cues.ts"), encoding="utf-8") as f:
        write(os.path.join(src, "lib", "cues.ts"), f.read())
    # The talking head at the cut's speed (timeline.json k): never re-written per video.
    with open(os.path.join(TOOLKIT, "templates", "remotion", "HeadVideo.tsx"), encoding="utf-8") as f:
        write(os.path.join(src, "lib", "HeadVideo.tsx"), f.read())
    # The concept-first cover still (components/specs/Thumbnail.md): each video draws its own scene into it.
    with open(os.path.join(TOOLKIT, "templates", "remotion", "Thumbnail.tsx"), encoding="utf-8") as f:
        write(os.path.join(src, "lib", "Thumbnail.tsx"), f.read())
    for name in ("cues.json", "cue_frames.json"):
        write(os.path.join(pub, "data", name), "{}\n")
    write(os.path.join(pub, "data", "trailer_ranges.json"), '{"ranges": []}\n')
    write(os.path.join(pub, "data", ".gitkeep"), "")
    return remotion


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--aspect", choices=["9:16", "16:9"], default="9:16")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--brand", type=int, choices=BRANDS, default=1)
    ap.add_argument("--maps", action="store_true", help="add maplibre-gl, turf and h3-js (a map world)")
    ap.add_argument("--code", action="store_true", help="add codehike (CodeMorph or DataStructureCanvas)")
    ap.add_argument("--lottie", action="store_true", help="add @remotion/lottie (LottieClip)")
    ap.add_argument("--stickman", action="store_true", help="copy the stick engine to src/stickman (StickFigure)")
    ap.add_argument("--no-mascot", action="store_true", help="switch the reel's ProgressMascot off")
    ap.add_argument("--work", default="work", help="work folder inside the project (a re-compose uses work/v2)")
    args = ap.parse_args()
    print(scaffold(args.project, args.aspect, args.force, args.brand, args.maps, args.work, args.code,
                   args.lottie, args.stickman, not args.no_mascot))


if __name__ == "__main__":
    main()