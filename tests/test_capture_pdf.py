"""tools/capture_pdf.py: a PDF source's quote found, cropped and boxed (autopilot issues #2, #3). Needs poppler."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from tests.tool_fixtures import REPO, tool

POPPLER = all(shutil.which(t) for t in ("pdfinfo", "pdftotext", "pdftoppm"))


def make_pdf(path, pages, title="Encryption Overview"):
    """A minimal text PDF: pages = [[line, ...], ...], Helvetica 14 pt, one line every 20 pt."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for lines in pages:
        text = "BT /F1 14 Tf 72 740 Td " + " ".join(
            f"({line}) Tj 0 -20 Td" for line in lines) + " ET"
        objs.append(f"<< /Length {len(text)} >>\nstream\n{text}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> "
                    f"/Contents {len(objs)} 0 R >>")
        kids.append(len(objs))
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>"
    objs.append(f"<< /Title ({title}) /CreationDate (D:20160405120000Z) >>")
    out, offsets = b"%PDF-1.4\n", []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info {len(objs)} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    with open(path, "wb") as f:
        f.write(out)


@unittest.skipUnless(POPPLER, "poppler-utils not installed")
class CapturePdfTest(unittest.TestCase):
    def run_tool(self, td, *args):
        r = subprocess.run(["python3", "-I", tool("capture_pdf.py"), os.path.join(td, "doc.pdf"), "--out-dir", td,
                            "--stem", "S1-doc", "--url", "https://example.org/doc.pdf", *args],
                           capture_output=True, text=True, cwd=REPO)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.td)
        make_pdf(os.path.join(self.td, "doc.pdf"), [
            ["Encryption Overview", "Technical white paper"],
            ["Intro text on page two."],
            ["The servers do not have access to the", "private keys of users, and users can verify keys.",
             "The Message Key changes for each message."]])

    def test_quote_across_lines_on_a_later_page(self):
        r = self.run_tool(self.td, "--quote", "The servers do not have access to the private keys of users",
                          "--also", "The Message Key changes")
        self.assertEqual((r["status"], r["quote_found"], r["page"]), ("ok", "exact", 3))
        self.assertEqual((r["title"], r["date"]), ("Encryption Overview", "2016-04-05"))
        with open(os.path.join(self.td, r["boxes"])) as f:
            boxes = json.load(f)
        self.assertEqual(len(boxes["rects"]), 2)                       # the quote spans two lines
        self.assertEqual(boxes["pdfPage"], 3)
        self.assertEqual(boxes["url"], "https://example.org/doc.pdf")
        self.assertEqual(len(boxes["extra"]), 1)
        for rect in boxes["rects"]:
            self.assertTrue(0 <= rect[0] and rect[0] + rect[2] <= boxes["imgW"] + 1, rect)
        self.assertTrue(os.path.isfile(os.path.join(self.td, r["file"])))
        self.assertEqual(r["head_file"], "S1-doc.head.png")              # page 1's title as the evidence head
        self.assertTrue(os.path.isfile(os.path.join(self.td, r["head_file"])))

    def test_a_missing_quote_is_text_not_found(self):
        r = self.run_tool(self.td, "--quote", "a sentence this edition does not have")
        self.assertEqual((r["status"], r["quote_found"], r["file"]), ("text-not-found", False, None))
        self.assertIn("3 pages", r["reason"])

    def test_a_rewritten_quote_matches_only_its_first_words(self):
        r = self.run_tool(self.td, "--quote", "The servers do not have access to anything at all")
        self.assertEqual((r["status"], r["quote_found"]), ("ok", "prefix"))
        self.assertIn("check the wording", r["reason"])

    def test_no_quote_shoots_the_top_of_page_one(self):
        r = self.run_tool(self.td)
        self.assertEqual((r["status"], r["page"], r["quote_found"]), ("ok", 1, None))

    def test_not_a_pdf_is_an_error(self):
        with open(os.path.join(self.td, "doc.pdf"), "w") as f:
            f.write("<html>blocked</html>")
        r = self.run_tool(self.td, "--quote", "x")
        self.assertEqual(r["status"], "error")


class CaptureSourcesPdfWiringTest(unittest.TestCase):
    def test_pdf_sources_go_to_capture_pdf_and_partial_quotes_try_the_backup(self):
        with open(tool("capture_sources.mjs"), encoding="utf-8") as f:
            src = f.read()
        self.assertIn("capture_pdf.py", src)
        self.assertIn("Download is starting", src)
        self.assertIn("quote_missing", src)
        self.assertIn("partial(attempts[0])", src)


if __name__ == "__main__":
    unittest.main()
