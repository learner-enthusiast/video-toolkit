"""tools/capture_lib.mjs: the ## Sources parser, quote matching and page-status checks. No browser, no network."""
import json
import os
import shutil
import tempfile
import unittest

from tests.tool_fixtures import REPO, run, tool, write

LIB = "file://" + tool("capture_lib.mjs")
CALL = """
const lib = await import(process.argv[1]);
const calls = JSON.parse(process.argv[2]);
console.log(JSON.stringify(calls.map(([name, ...args]) => lib[name](...args) ?? null)));
"""


def calls(*requests):
    r = run(["node", "--input-type=module", "-e", CALL, LIB, json.dumps(requests)])
    return json.loads(r.stdout)


def call(name, *args):
    return calls([name, *args])[0]


SCRIPT = """# Reel
`[B03 | SPLIT]` · "Uber says" → the claim [S2] [S9]

## Sources
```
S2  https://www.uber.com/blog/h3/
    quote: "every active car in memory"     ← exact text or number to find on the page
    beat: 3 · use: proof · priority: must   ← use = proof | visual | context
    backup: https://github.com/uber/h3
    backup-quote: "cars · in memory"
S3  find the source: Uber's peak request rate
    beat: B05 · use: proof · priority: nice
S6  https://h3geo.org/
    use: context
```

## Close
S7  https://not-a-source.example/
"""

OLD = """## Web captures (Claude takes these with Playwright)
| # | URL (or "find the source") | Capture | For beat | Focus on |
|---|---|---|---|---|
| 01 | https://redis.io/docs/ | element: the table | B2 | the "per 1M tokens" row |
| 02 | find the source | full page | 12 | the headline |
| 03 | <https://…> | <element: the pricing table> | <B2> | <the row> |
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class ParseTest(unittest.TestCase):
    def test_sources_section(self):
        out = call("parseSources", SCRIPT)
        self.assertEqual((out["format"], out["errors"]), ("sources", []))
        self.assertEqual([s["id"] for s in out["sources"]], ["S2", "S3", "S6"])
        s2, s3, s6 = out["sources"]
        self.assertEqual(s2["quote"], "every active car in memory")
        self.assertEqual(s2["backup_quote"], "cars · in memory")
        self.assertEqual((s2["beat"], s2["use"], s2["priority"]), ("B03", "proof", "must"))
        self.assertEqual(s2["backup"], "https://github.com/uber/h3")
        self.assertIsNone(s3["url"])
        self.assertTrue(s3["find"].startswith("find the source"))
        self.assertEqual((s6["use"], s6["quote"]), ("context", None))
        self.assertEqual(len(out["warnings"]), 1)
        self.assertIn("[S9]", out["warnings"][0])

    def test_bad_values_and_repeated_ids_are_errors(self):
        out = call("parseSources", "## Sources\nS1  https://a.example/\n    use: evidence\nS1  https://b.example/\nS2  uber.com\n")
        text = " ".join(out["errors"])
        for expected in ("use must be", "repeated source IDs: S1", "expected a URL"):
            self.assertIn(expected, text)

    def test_old_web_captures_table_is_still_read(self):
        out = call("parseSources", OLD)
        self.assertEqual(out["format"], "web-captures")
        first, second = out["sources"]
        self.assertEqual((first["id"], first["url"], first["quote"], first["beat"], first["use"]),
                         ("S1", "https://redis.io/docs/", "per 1M tokens", "B02", "visual"))
        self.assertEqual((second["url"], second["quote"], second["beat"]), (None, None, "B12"))

    def test_templates_have_no_filled_sources_or_errors(self):
        for name in ("script-reel.md", "script-tutorial.md", "script-project-demo.md"):
            with self.subTest(template=name):
                with open(os.path.join(REPO, "templates", name), encoding="utf-8") as f:
                    out = call("parseSources", f.read())
                self.assertEqual((out["sources"], out["errors"], out["warnings"]), ([], [], []))


def match(segments, quote):
    index = call("buildIndex", segments)
    hit = call("findQuote", index["text"], quote)
    return index, hit


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class QuoteTest(unittest.TestCase):
    def test_quote_marks_dashes_and_whitespace_are_normalised(self):
        _, hit = match([{"t": "Uber’s “surge” –  pri­cing\n\tmodel"}], 'Uber\'s "surge" - pricing model')
        self.assertEqual(hit["kind"], "exact")

    def test_a_match_spans_links_and_maps_back_to_the_dom(self):
        index, hit = match([{"t": "we keep every "}, {"t": "active car"}, {"t": " in memory."}], "every active car in memory")
        self.assertEqual(hit["kind"], "exact")
        self.assertEqual(call("rangeOf", index["map"], hit), [0, 8, 2, 10])

    def test_block_boundaries_do_not_glue_words(self):
        index, hit = match([{"t": "end of one"}, {"t": "next block", "br": True}], "one next block")
        self.assertEqual(hit["kind"], "exact")
        self.assertEqual(call("rangeOf", index["map"], hit), [0, 7, 1, 10])

    def test_case_differences_still_match(self):
        self.assertEqual(match([{"t": "SURGE PRICING in hexagons"}], "surge pricing in hexagons")[1]["kind"], "exact")

    def test_a_number_is_never_found_inside_a_longer_one(self):
        for page in ("500 requests", "1,50 requests", "1.50 requests", "a50 requests"):
            with self.subTest(page=page):
                self.assertIsNone(match([{"t": page}], "50 requests")[1])
        self.assertIsNone(match([{"t": "it costs $50.5 now"}], "costs $50")[1])
        self.assertIsNotNone(match([{"t": "it costs $50. Then more"}], "costs $50")[1])

    def test_a_later_whole_word_hit_wins_over_an_earlier_partial_one(self):
        _, hit = match([{"t": "1500 drivers, then 500 drivers"}], "500 drivers")
        self.assertEqual(hit["start"], 19)

    def test_prefix_fallback_is_the_first_six_words(self):
        _, hit = match([{"t": "We keep every active car in memory across the whole fleet."}],
                       "We keep every active car in a very large cache")
        self.assertEqual((hit["kind"], hit["text"]), ("prefix", "We keep every active car in"))

    def test_prefix_never_drops_a_number_from_the_quote(self):
        self.assertIsNone(match([{"t": "The service now handles all the traffic we send it every day"}],
                                "The service now handles all the 40 million trips")[1])

    def test_short_quotes_have_no_prefix_fallback(self):
        self.assertIsNone(match([{"t": "one billion rows every day"}], "one billion lookups every second")[1])

    def test_lines_are_merged_per_printed_line(self):
        rects = [{"x": 10, "y": 100, "width": 50, "height": 20}, {"x": 60, "y": 101, "width": 40, "height": 20},
                 {"x": 10, "y": 130, "width": 30, "height": 20}, {"x": 0, "y": 160, "width": 1, "height": 20}]
        lines = call("lineRects", rects)
        self.assertEqual(lines, [[10, 100, 90, 21], [10, 130, 30, 20]])
        self.assertEqual(call("unionRect", lines), [10, 100, 90, 50])


ARTICLE = "An ordinary article about maps and grids. " * 100


def status(**page):
    page = {"http": 200, "title": "A page", "bodyText": ARTICLE, **page}
    return call("classify", page)["status"]


EXACT = {"kind": "exact"}
PREFIX = {"kind": "prefix"}


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class StatusTest(unittest.TestCase):
    def test_blocked(self):
        for code in (403, 429, 503):
            self.assertEqual(status(http=code), "blocked")
        self.assertEqual(status(title="Just a moment..."), "blocked")
        self.assertEqual(status(title="Attention Required! | Cloudflare"), "blocked")
        self.assertEqual(status(bodyText="  "), "blocked")
        for text in ("Please complete the CAPTCHA to continue. " * 3, "Verify you are human before you can see this site. " * 2,
                     "Access Denied. You don't have permission to access this resource on this server, reference 18."):
            self.assertEqual(status(bodyText=text, quote="x y"), "blocked", text)

    def test_an_article_about_captchas_is_not_blocked(self):
        text = ARTICLE + " how a captcha decides access denied"
        self.assertEqual(status(bodyText=text, quote="maps and grids", match=EXACT), "ok")
        self.assertEqual(status(bodyText=text), "ok")

    def test_other_failures_are_errors_not_missing_text(self):
        self.assertEqual(status(http=404, quote="a b"), "error")
        self.assertEqual(status(navError="net::ERR_NAME_NOT_RESOLVED"), "error")

    def test_paywall(self):
        self.assertEqual(status(http=402), "paywall")
        self.assertEqual(status(quote="a b", paywallMarker=True), "paywall")
        self.assertEqual(status(bodyText=ARTICLE + "Subscribe to continue reading", quote="a b"), "paywall")
        # cut off before the quote ends: only its first words are on the page, then the gate
        self.assertEqual(status(bodyText=ARTICLE + "This article is for paid subscribers", quote="a b", match=PREFIX), "paywall")

    def test_a_visible_quote_is_ok_even_on_a_page_with_a_paywall_marker(self):
        self.assertEqual(status(quote="maps and grids", match=EXACT, paywallMarker=True), "ok")

    def test_ok_prefix_and_text_not_found(self):
        self.assertEqual(status(quote="a b", match=EXACT), "ok")
        self.assertEqual(status(), "ok")
        self.assertEqual(status(quote="not on the page"), "text-not-found")
        weak = call("classify", {"http": 200, "bodyText": ARTICLE, "quote": "a b", "match": PREFIX})
        self.assertEqual(weak["status"], "ok")
        self.assertIn("check the wording", weak["reason"])


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class OutputTest(unittest.TestCase):
    def test_printed_date_is_read_only_near_the_headline(self):
        found, far, none = calls(
            ["printedDate", "Menu\nH3: a grid\nBy someone / June 27, 2018\nText", "H3: a grid"],
            ["printedDate", "H3: a grid " + ARTICLE + " 1 May 2020", "H3: a grid"],
            ["printedDate", "June 27, 2018", "Not on the page"])
        self.assertEqual((found, far, none), ("June 27, 2018", None, None))

    def test_tile_labels(self):
        base = {"id": "S5", "url": "https://a", "used_url": "https://a", "quote_found": None}
        self.assertEqual(call("tileLabel", {**base, "status": "blocked"}), "S5 · blocked")
        self.assertEqual(call("tileLabel", {**base, "status": "ok", "used_url": "https://b"}), "S5 · ok · backup")
        archived = call("archiveUrl", "https://a/x")
        self.assertEqual(archived, "https://web.archive.org/web/2if_/https://a/x")
        self.assertEqual(call("tileLabel", {**base, "status": "ok", "used_url": archived}), "S5 · ok · archive")

    def test_captures_md_keeps_hand_written_rows(self):
        entry = {"id": "S2", "url": "https://a", "used_url": "https://a", "status": "ok", "file": "S2-a.png"}
        first = call("capturesMd", None, [entry])
        second = call("capturesMd", first + "\n| hand row |\n", [{**entry, "status": "blocked"}])
        self.assertIn("| hand row |", second)
        self.assertIn("blocked", second)
        self.assertEqual(second.count("capture_sources:start"), 1)


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class CliTest(unittest.TestCase):
    """Argument and guard paths: all stop before the browser (CI has no Playwright)."""

    def cli(self, project, *args):
        return run(["node", tool("capture_sources.mjs"), project, *args], check=False)

    def test_parse_only_twins_and_existing_manifests(self):
        with tempfile.TemporaryDirectory() as td:
            write(os.path.join(td, "script.md"), "## Sources\nS1  https://a.example/\n")
            parsed = self.cli(td, "--parse-only")
            self.assertEqual(parsed.returncode, 0, parsed.stderr)
            self.assertEqual(json.loads(parsed.stdout)["sources"][0]["id"], "S1")
            write(os.path.join(td, "work", "captures", "manifest.json"), '{"sources": []}')
            again = self.cli(td)
            self.assertEqual(again.returncode, 2)
            self.assertIn("--only", again.stderr)
            write(os.path.join(td, "project-state.json"), '{"twin_of": "reel"}')
            twin = self.cli(td, "--force")
            self.assertEqual(twin.returncode, 2)
            self.assertIn("never re-capture", twin.stderr)

    def test_a_rerun_batch_after_a_completed_capture_is_done_not_failed(self):
        with tempfile.TemporaryDirectory() as td:
            script = os.path.join(td, "script.md")
            write(script, "## Sources\nS1  https://a.example/\n")
            write(os.path.join(td, "work", "captures", "manifest.json"),
                  '{"sources": [{"id": "S1", "url": "https://a.example/", "status": "blocked"}]}')
            index = os.path.join(td, "work", "captures.json")
            write(index, '{"captures": []}')
            os.utime(script, (1, 1))
            done = self.cli(td)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("already captured", done.stdout)
            write(script, "## Sources\nS1  https://b.example/\n")   # changed source: still refused
            os.utime(index, (1, 1))
            changed = self.cli(td)
            self.assertEqual(changed.returncode, 2)
            self.assertIn("--only", changed.stderr)


if __name__ == "__main__":
    unittest.main()
