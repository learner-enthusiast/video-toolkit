"""Doc lint: catches config drift in the toolkit's markdown (tracked and new, non-ignored files)."""

import re
import subprocess
import unittest
from pathlib import Path

from tools.script_beats import id_problems, parse_beats

ROOT = Path(__file__).resolve().parents[1]

# A line that lost its head: starts with ", " or with one space then a capital or a backtick.
ORPHAN = re.compile(r"^(, | [A-Z`])")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")

REQUIRED_PHRASES = ("Never cut a script line before the speed cap", "until it fits, without stopping")
CUT_SKILLS = (".claude/skills/reel/SKILL.md", ".claude/skills/coding-video/SKILL.md")

NO_SHORT_REEL = (".claude/skills/reel/SKILL.md", "templates/script-reel.md")
SHORT_REEL = re.compile(r"30\s*[–-]\s*60 ?s\b")
OLD_PACE = re.compile(r"140\s*wpm", re.I)
# -14 next to LUFS in any order, or the old "-14 to -16" range.
OLD_LOUDNESS = re.compile(
    r"LUFS.*(?<![\w.])[−-]14(?:\.0)?(?![\d.])"
    r"|(?<![\w.])[−-]14(?:\.0)?\s*(?:LUFS|to\s*[−-]16)"
)
# New scripts have no greeting: it may be named only on a line that says it is for old recordings.
GREETING = re.compile(r"nam[ao]sh?kar|namaste|नमस्कार", re.I)
LEGACY = re.compile(r"\blegacy\b|\bold(?:er)?[- ](?:recording|project)s?\b", re.I)
# Shapes that put the series tag before the hook.
TAG_FIRST = (
    re.compile(r'\bseries tag\b[^.]*\bthen\b[^.]*\bhook\b', re.I),
    re.compile(r'\b(?:open|opens|start|starts) with\s+(?:the\s+|a\s+)?(?:spoken\s+)?series tag\b', re.I),
)


def greeting_without_legacy(line):
    return bool(GREETING.search(line)) and not LEGACY.search(line)

PATH_PREFIXES = ("pipeline/", "components/", "tools/", "templates/", "config/", ".claude/")
# Documented as per-project, so they don't exist in the toolkit.
PER_PROJECT_PREFIXES = ("work/", "projects/")
# Gitignored and installed per clone by /setup, so absent in CI.
PER_CLONE_PREFIXES = (".claude/skills/remotion-", "components/code/vendor/agent-shuriken",
                      ".claude/skills/stickman-video/",
                      "config/machine.json")   # written by tools/jobs/machine_probe.py on the first batch
# Per-video tool settings, written as paths relative to a project's work/ folder.
PER_PROJECT_CONFIGS = {f"config/{name}.json" for name in
                       ("build_cfg", "build_edl", "hook", "build_timeline", "motion", "qa_sync", "render_chain")}
PLACEHOLDER = re.compile(r"[<>*{}$…|]")


def md_files():
    out = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", "*.md"],
        cwd=ROOT,
    ).decode()
    for rel in sorted(set(filter(None, out.split("\0")))):
        parts = Path(rel).parts
        if parts[0] == "docs" or "references" in parts or not (ROOT / rel).is_file():
            continue
        yield rel


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def orphan_lines(text):
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        marker = FENCE.match(line)
        if marker:
            if fence is None:
                fence = marker[1]
            elif marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                fence = None
        elif fence is None and ORPHAN.match(line):
            yield number, line


def repo_paths(text):
    for span in re.findall(r"`([^`\n]+)`", text):
        for token in span.split():
            token = token.strip("\"'(),;").rstrip(".:")
            token = re.split(r"#|:\d", token)[0]
            if (token.startswith(PER_PROJECT_PREFIXES + PER_CLONE_PREFIXES) or token in PER_PROJECT_CONFIGS
                    or PLACEHOLDER.search(token)):
                continue
            if token.startswith(PATH_PREFIXES):
                yield token


def matches(files, predicate):
    return [
        f"{rel}:{number}: {line[:120]}"
        for rel in files
        for number, line in enumerate(read(rel).splitlines(), 1)
        if predicate(line)
    ]


def skills_and_templates():
    return [
        rel for rel in md_files()
        if rel.startswith("templates/")
        or (rel.startswith(".claude/skills/") and rel.endswith("/SKILL.md"))
    ]


class DocLintTest(unittest.TestCase):
    def test_no_orphaned_fragments(self):
        bad = [f"{rel}:{n}: {line[:120]}" for rel in md_files() for n, line in orphan_lines(read(rel))]
        self.assertEqual(bad, [])

    def test_cut_skills_keep_the_hard_rules(self):
        for rel in CUT_SKILLS:
            for phrase in REQUIRED_PHRASES:
                with self.subTest(file=rel, phrase=phrase):
                    self.assertIn(phrase, read(rel))

    def test_no_short_reel_target(self):
        self.assertEqual(matches(NO_SHORT_REEL, SHORT_REEL.search), [])

    def test_no_old_pace(self):
        self.assertEqual(matches(md_files(), OLD_PACE.search), [])

    def test_no_old_loudness(self):
        self.assertEqual(matches(md_files(), OLD_LOUDNESS.search), [])

    def test_no_greeting_in_a_new_script_opener(self):
        bad = matches(opener_files(), greeting_without_legacy)
        self.assertEqual(bad, [])

    def test_hook_comes_before_the_series_tag(self):
        bad = matches(opener_files(), lambda line: any(p.search(line) for p in TAG_FIRST))
        self.assertEqual(bad, [])

    def test_house_numbers_opener(self):
        house = read("CLAUDE.md").split("## House numbers", 1)[1].split("\n## ", 1)[0]
        opener = next(line for line in house.splitlines() if line.startswith("- **Opener:**"))
        self.assertTrue(opener.startswith("- **Opener:** hook first"))
        self.assertIn("**No greeting.**", opener)

    def test_backticked_repo_paths_exist(self):
        bad = sorted({
            f"{rel}: {path}"
            for rel in md_files() for path in repo_paths(read(rel))
            if not (ROOT / path).exists()
        })
        self.assertEqual(bad, [])


def opener_files():
    """Everything that says how a new script opens (CLAUDE.md holds House numbers)."""
    return ["CLAUDE.md", "SKILLS.md"] + [
        rel for rel in md_files()
        if rel.startswith(("templates/", "series/", "pipeline/", ".claude/skills/"))
    ]


KB = 1024
# Files re-sent on every turn or read at every stage start: keep them small.
BUDGETS = {
    "CLAUDE.md": 9 * KB,
    "brand.md": 6 * KB,
    ".claude/skills/reel/SKILL.md": 7 * KB,
    ".claude/skills/coding-video/SKILL.md": 7 * KB,
    "components/index.md": 7 * KB,
    ".claude/skills/hindi-twin/SKILL.md": 5 * KB,
    "pipeline/autopilot-stage.md": int(2.5 * KB),
}
PIPELINE_BUDGET = 10 * KB
OVER_BUDGET_REASONS = {
    "pipeline/clean-audio.md": "reference for tools/clean_audio.py internals; read only to debug the cleaner, not by a stage",
}
# Files whose Gotchas are one-line rules, with the evidence in docs/lessons.md.
LEAN_GOTCHAS = ("hindi-twin", "take-selection", "qa", "composition", "delegation", "transcribe", "video-inspect",
                "render", "gpu", "thumbnail", "trailer", "subtitles")
MAX_RULE = 200


def size(rel):
    return (ROOT / rel).stat().st_size


def gotcha_lines(text):
    inside = False
    for line in text.splitlines():
        if line.strip() in ("**Gotchas**", "## Gotchas"):
            inside = True
        elif inside and (line.startswith("## ") or re.match(r"^\*\*[^*]+\*\*$", line)):
            inside = False
        elif inside and line.strip():
            yield line


class SizeBudgetTest(unittest.TestCase):
    def test_always_and_stage_read_files_fit(self):
        over = [f"{rel}: {size(rel)} > {limit}" for rel, limit in BUDGETS.items() if size(rel) > limit]
        self.assertEqual(over, [])

    def test_pipeline_docs_fit(self):
        over = [
            f"{path.name}: {path.stat().st_size} > {PIPELINE_BUDGET}"
            for path in sorted((ROOT / "pipeline").glob("*.md"))
            if path.stat().st_size > PIPELINE_BUDGET
            and f"pipeline/{path.name}" not in OVER_BUDGET_REASONS
        ]
        self.assertEqual(over, [])

    def test_allow_list_is_not_stale(self):
        for rel, reason in OVER_BUDGET_REASONS.items():
            self.assertTrue(reason)
            self.assertGreater(size(rel), PIPELINE_BUDGET, f"{rel} fits now: remove it from the allow-list")

    def test_gotchas_are_one_line_rules(self):
        bad = []
        for name in LEAN_GOTCHAS:
            lines = list(gotcha_lines(read(f"pipeline/{name}.md")))
            self.assertTrue(lines, f"{name}.md has no Gotchas list")
            bad += [f"{name}.md: {len(line)} chars: {line[:90]}" for line in lines
                    if not line.startswith("- ") or len(line) > MAX_RULE]
        self.assertEqual(bad, [])


class ComponentIndexTest(unittest.TestCase):
    def test_every_listed_component_has_a_spec(self):
        text = read("components/index.md")
        self.assertIn("components/specs/<Name>.md", text)
        groups = text.split("## Find by intent", 1)[1]
        names = [
            item.replace("✓", "").replace("⇕", "").replace("◇", "").strip()
            for line in groups.splitlines() if line.startswith("- **")
            for item in line.split(":**", 1)[1].split(" · ")
        ]
        self.assertGreater(len(names), 150)
        missing = sorted({n for n in names if not (ROOT / "components" / "specs" / f"{n}.md").is_file()})
        self.assertEqual(missing, [])


SCRIPT_TEMPLATES = ("templates/script-reel.md", "templates/script-tutorial.md", "templates/script-project-demo.md")


class ScriptTemplateBeatsTest(unittest.TestCase):
    def test_beat_ids_are_present_unique_and_in_order(self):
        for rel in SCRIPT_TEMPLATES:
            with self.subTest(template=rel):
                beats = parse_beats(read(rel))
                ids = [b["id"] for b in beats]
                self.assertGreaterEqual(len(ids), 5)
                self.assertEqual(id_problems(ids), [])
                # templates have no gaps, so a copied script starts clean
                self.assertEqual(ids, [f"B{n:02d}" for n in range(1, len(ids) + 1)])

    def test_the_hook_beat_comes_before_the_series_tag_beat(self):
        for rel in SCRIPT_TEMPLATES:
            with self.subTest(template=rel):
                lines = read(rel).splitlines()
                first, second = (lines[b["line"] - 1] for b in parse_beats(read(rel))[:2])
                self.assertIn("hook", first.lower())
                self.assertNotIn("number N", first)
                self.assertIn("This is <Series>, number N.", second)


class DocLintRuleTest(unittest.TestCase):
    """The rules themselves, on known good and bad lines."""

    def test_orphan_rule(self):
        text = ", lost head\n Always lost\n `x` lost\n  Indented continuation\n```\n Fenced\n```\n- ok"
        self.assertEqual([n for n, _ in orphan_lines(text)], [1, 2, 3])

    def test_loudness_rule(self):
        for bad in ("at -14 to -16 LUFS", "to a reel's −14 LUFS / TP −1", "−16 LUFS (may say −14)", "-14.0 LUFS"):
            self.assertTrue(OLD_LOUDNESS.search(bad), bad)
        for good in ("−16 ± 0.5 LUFS", "duck at -14 dB", "dated 2026-11-14, LUFS"):
            self.assertFalse(OLD_LOUDNESS.search(good), good)

    def test_greeting_rule(self):
        for bad in ('`[B02 | HEAD]` · "Namoshkar!"', "[B02 | HEAD] Namoshkar!", 'then "Namaskar!" with folded hands',
                    '- **Opener:** hook first, then "Namoshkar!"'):
            self.assertTrue(greeting_without_legacy(bad), bad)
        for good in ('Legacy: a recorded "Namoshkar!" stays after the hook.',
                     'so is a recorded "Namoshkar!" in older projects.', "- Legacy (older recordings only): Namoshkar!"):
            self.assertFalse(greeting_without_legacy(good), good)

    def test_tag_order_rule(self):
        for bad in ("Say the series tag, then the hook", "Every episode opens with the series tag"):
            self.assertTrue(any(p.search(bad) for p in TAG_FIRST), bad)
        self.assertFalse(any(p.search("hook first, then the series tag") for p in TAG_FIRST))

    def test_path_rule(self):
        text = "`vt-python tools/x.py a` `pipeline/qa.md:12` `work/a.json` `components/specs/<Name>.md`"
        self.assertEqual(list(repo_paths(text)), ["tools/x.py", "pipeline/qa.md"])


if __name__ == "__main__":
    unittest.main()
