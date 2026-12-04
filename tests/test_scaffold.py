import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from tools import scaffold_remotion
from tools.scaffold_remotion import remotion_version, scaffold


class ScaffoldTest(unittest.TestCase):
    def test_scaffold_structure(self):
        with tempfile.TemporaryDirectory() as td:
            proj = os.path.join(td, "p")
            os.makedirs(proj)
            path = scaffold(proj, "9:16")
            self.assertTrue(os.path.isfile(os.path.join(path, "package.json")))
            self.assertTrue(os.path.isfile(os.path.join(path, "src", "lib", "layout.ts")))
            self.assertTrue(os.path.isfile(os.path.join(path, "src", "Root.tsx")))
            self.assertTrue(os.path.islink(os.path.join(path, "src", "shared")))
            with open(os.path.join(path, "package.json")) as pf:
                pkg = json.load(pf)
            self.assertEqual(pkg["dependencies"]["remotion"], remotion_version())

    def test_thumbnail_template_is_copied_next_to_cues(self):
        with tempfile.TemporaryDirectory() as td:
            lib = os.path.join(scaffold(td, "9:16"), "src", "lib")
            self.assertTrue(os.path.isfile(os.path.join(lib, "cues.ts")))
            with open(os.path.join(lib, "Thumbnail.tsx"), encoding="utf-8") as copy:
                code = copy.read()
            with open(os.path.join("templates", "remotion", "Thumbnail.tsx"), encoding="utf-8") as template:
                self.assertEqual(code, template.read())
            # the copy sits in src/lib/, so its theme import must resolve through the src/shared symlink
            self.assertIn("from '../shared/theme'", code)
            self.assertTrue(os.path.isfile(os.path.join(lib, "..", "shared", "theme.ts")))

    @unittest.skipUnless(shutil.which("npm"), "needs Node")
    def test_a_project_without_flags_type_checks(self):
        with tempfile.TemporaryDirectory() as td:
            path = scaffold(td, "9:16")
            # src/lib/cues.ts imports the timeline, which the Cut stage writes, not the scaffold
            with open(os.path.join(path, "public", "data", "timeline.json"), "w") as tf:
                tf.write('{"words": []}\n')
            for cmd in (["npm", "install", "--prefer-offline", "--ignore-scripts", "--no-audit", "--no-fund"],
                        ["npx", "--no-install", "tsc", "--noEmit", "-p", "."]):
                run = subprocess.run(cmd, cwd=path, capture_output=True, text=True, timeout=600)
                self.assertEqual(run.returncode, 0, f"{' '.join(cmd)}\n{run.stdout}{run.stderr}")

    def test_refuse_non_empty(self):
        with tempfile.TemporaryDirectory() as td:
            proj = os.path.join(td, "p")
            rem = os.path.join(proj, "work", "remotion")
            os.makedirs(rem)
            with open(os.path.join(rem, "keep.txt"), "w") as kf:
                kf.write("x")
            with self.assertRaises(SystemExit):
                scaffold(proj, "9:16")

    def test_lottie_packages_only_with_the_flag(self):
        for lottie in (False, True):
            with self.subTest(lottie=lottie), tempfile.TemporaryDirectory() as td:
                with open(os.path.join(scaffold(td, "9:16", lottie=lottie), "package.json")) as pf:
                    deps = json.load(pf)["dependencies"]
                self.assertEqual(deps.get("@remotion/lottie"), remotion_version() if lottie else None)
                self.assertEqual("lottie-web" in deps, lottie)

    def test_stick_engine_is_copied_only_with_the_flag(self):
        # the engine is downloaded by /setup, so CI stands in its own
        with tempfile.TemporaryDirectory() as engine:
            open(os.path.join(engine, "stick.tsx"), "w").close()
            with mock.patch.object(scaffold_remotion, "STICK_ENGINE", engine):
                for stickman in (False, True):
                    with self.subTest(stickman=stickman), tempfile.TemporaryDirectory() as td:
                        path = scaffold(td, "9:16", stickman=stickman)
                        self.assertEqual(os.path.isfile(os.path.join(path, "src", "stickman", "stick.tsx")), stickman)
                        with open(os.path.join(path, "tsconfig.json")) as cfg:
                            self.assertEqual("src/shared/StickFigure" in json.load(cfg)["exclude"], not stickman)

    def test_missing_stick_engine_fails_before_writing(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.object(scaffold_remotion, "STICK_ENGINE", "/nowhere"):
            with self.assertRaises(SystemExit):
                scaffold(td, "9:16", stickman=True)
            self.assertEqual(os.listdir(td), [])

    def test_brand_is_written_to_env(self):
        for brand in (1, 2, 3, 4):
            with self.subTest(brand=brand), tempfile.TemporaryDirectory() as td:
                path = scaffold(td, "9:16", brand=brand)
                with open(os.path.join(path, ".env")) as env:
                    self.assertEqual(env.read(), f"REMOTION_BRAND={brand}\n")

    def test_default_brand_is_1(self):
        with tempfile.TemporaryDirectory() as td:
            path = scaffold(td, "9:16")
            with open(os.path.join(path, ".env")) as env:
                self.assertEqual(env.read(), "REMOTION_BRAND=1\n")

    def test_unknown_brand_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            for brand in (0, 5, "2"):
                with self.subTest(brand=brand), self.assertRaises(SystemExit):
                    scaffold(td, "9:16", brand=brand)
            self.assertFalse(os.path.exists(os.path.join(td, "work")))

    def test_remotion_packages_share_one_version(self):
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(scaffold(td, "9:16"), "package.json")) as pf:
                deps = json.load(pf)["dependencies"]
            self.assertEqual({v for k, v in deps.items() if k == "remotion" or k.startswith("@remotion/")}, {remotion_version()})

    def test_motion_packages_are_always_added_and_sfx_is_not(self):
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(scaffold(td, "9:16"), "package.json")) as pf:
                deps = json.load(pf)["dependencies"]
            for name in ("paths", "transitions", "motion-blur", "shapes", "noise"):
                self.assertEqual(deps[f"@remotion/{name}"], remotion_version())
            self.assertNotIn("@remotion/sfx", deps)

    def test_map_libraries_only_with_the_maps_flag(self):
        maps = {"maplibre-gl", "@turf/turf", "h3-js"}
        for flag in (False, True):
            with self.subTest(maps=flag), tempfile.TemporaryDirectory() as td:
                with open(os.path.join(scaffold(td, "9:16", maps=flag), "package.json")) as pf:
                    deps = json.load(pf)["dependencies"]
                self.assertEqual(maps & set(deps), maps if flag else set())

    def test_code_hike_only_with_the_code_flag(self):
        for flag in (False, True):
            with self.subTest(code=flag), tempfile.TemporaryDirectory() as td:
                with open(os.path.join(scaffold(td, "9:16", code=flag), "package.json")) as pf:
                    deps = json.load(pf)["dependencies"]
                self.assertEqual("codehike" in deps, flag)

    def test_tsc_skips_shared_code_whose_packages_are_not_installed(self):
        for maps, code in ((False, False), (True, False), (False, True), (True, True)):
            with self.subTest(maps=maps, code=code), tempfile.TemporaryDirectory() as td:
                with open(os.path.join(scaffold(td, "9:16", maps=maps, code=code), "tsconfig.json")) as tf:
                    excluded = set(json.load(tf)["exclude"])
                self.assertEqual("src/shared/MapWorld" in excluded, not maps)
                self.assertEqual("src/shared/MapView" in excluded, not maps)
                self.assertEqual("src/shared/worlds/CodeMorph" in excluded, not code)
        for path in ("MapWorld", "worlds/CodeMorph", "worlds/DataStructureCanvas"):
            self.assertTrue(os.path.isdir(os.path.join("components", "code", path)), path)

    def test_work_folder_can_be_changed(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(scaffold(td, "9:16", work="work/v2"), os.path.join(td, "work/v2", "remotion"))
            self.assertFalse(os.path.exists(os.path.join(td, "work", "remotion")))


if __name__ == "__main__":
    unittest.main()