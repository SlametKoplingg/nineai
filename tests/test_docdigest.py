"""Offline tests for docdigest.py and its wiring in serve.py.

No model call, no network, no task data: every fixture is built here.
Run: python3 -m unittest discover -s ple-agent/tests -v
"""

import io
import os
import sys
import tempfile
import unittest
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import docdigest as dd


def make_docx(paras, headings=(), tables=0):
    body = []
    for h in headings:
        body.append(
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
            f"<w:r><w:t>{h}</w:t></w:r></w:p>"
        )
    for p in paras:
        body.append(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>")
    for i in range(tables):
        body.append(
            "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Item</w:t></w:r></w:p></w:tc>"
            f"<w:tc><w:p><w:r><w:t>State {i}</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
        )
    xml = ('<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
           'wordprocessingml/2006/main"><w:body>' + "".join(body) + "</w:body></w:document>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


def make_xlsx(sheets):
    """sheets: {name: [[cell, ...], ...]} -- values as shared strings."""
    shared, idx = [], {}
    for rows in sheets.values():
        for row in rows:
            for cell in row:
                if cell not in idx:
                    idx[cell] = len(shared)
                    shared.append(cell)
    sst = ('<?xml version="1.0"?><sst xmlns="http://schemas.openxmlformats.org/'
           'spreadsheetml/2006/main">' + "".join(f"<si><t>{s}</t></si>" for s in shared) + "</sst>")
    wb = ('<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/'
          'spreadsheetml/2006/main"><sheets>' + "".join(
              f'<sheet name="{n}" sheetId="{i + 1}"/>' for i, n in enumerate(sheets)) +
          "</sheets></workbook>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/workbook.xml", wb)
        z.writestr("xl/sharedStrings.xml", sst)
        for i, rows in enumerate(sheets.values(), start=1):
            cells = []
            for r, row in enumerate(rows, start=1):
                cs = "".join(
                    f'<c r="{chr(64 + c)}{r}" t="s"><v>{idx[v]}</v></c>'
                    for c, v in enumerate(row, start=1))
                cells.append(f'<row r="{r}">{cs}</row>')
            z.writestr(
                f"xl/worksheets/sheet{i}.xml",
                '<?xml version="1.0"?><worksheet><dimension ref="A1:B2"/><sheetData>'
                + "".join(cells) + "</sheetData></worksheet>")
    return buf.getvalue()


def make_pdf(lines, compress=True):
    """A minimal one-page PDF with Tj text, Flate-compressed by default."""
    content = "BT /F1 12 Tf 72 720 Td " + " ".join(
        f"({ln}) Tj 0 -14 Td" for ln in lines) + " ET"
    raw = content.encode("latin-1")
    body = zlib.compress(raw) if compress else raw
    filt = "/Filter/FlateDecode " if compress else ""
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< {filt}/Length {len(body)} >>\nstream\n".encode() + body + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    for i, o in enumerate(objs, start=1):
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    out += b"trailer\n<< /Root 1 0 R >>\n%%EOF\n"
    return bytes(out)


EML = """From: Bianca Ortiz <bianca@ocotillo.example>
To: Gordon Selby <gordon@cfdme.example>
Subject: Amended test numbers
Date: Fri, 10 Oct 2025 08:12:00 -0700

Gordon,

The amended readings are 118 min and 163 min, not what the report says.

Bianca
"""


class TestKinds(unittest.TestCase):

    def test_kind_by_suffix_and_magic(self):
        self.assertEqual(dd.kind_of("a/b.pdf", b"%PDF-1.4"), "pdf")
        self.assertEqual(dd.kind_of("x.docx", b"PK\x03\x04"), "docx")
        self.assertEqual(dd.kind_of("notes.txt", b"hello"), "text")
        self.assertEqual(dd.kind_of("drawing.png", b"\x89PNG"), "image")
        self.assertEqual(dd.kind_of("cases/0/p_rgh", b"\x00\x01\x02"), "binary")


class TestPdf(unittest.TestCase):

    def test_flate_and_plain_streams_give_the_same_text(self):
        lines = ["Governing criterion 181 C at 131 min", "Acceptance limit 11.8 min"]
        for compress in (True, False):
            text = dd.pdf_text(make_pdf(lines, compress))
            self.assertIn("Governing criterion", text)
            self.assertIn("131 min", text)

    def test_broken_pdf_does_not_raise(self):
        self.assertEqual(dd.pdf_text(b"%PDF-1.4 garbage"), "")


class TestDocx(unittest.TestCase):

    def test_headings_paragraphs_and_tables(self):
        data = make_docx(["Body sentence with 13 min lag."], headings=["1. Purpose"], tables=2)
        heads, body, tables = dd.docx_parts(data)
        self.assertEqual(heads, ["1. Purpose"])
        self.assertIn("13 min lag", body)
        self.assertEqual(tables, 2)
        text = dd.digest("memo.docx", data)
        self.assertIn("memo.docx", text)
        self.assertIn("13 min lag", text)


class TestXlsx(unittest.TestCase):

    def test_sheets_named_and_cells_read(self):
        data = make_xlsx({"Change Orders": [["CO-002", "EXECUTED"]],
                          "Schedule": [["Task", "Owner"]]})
        parts = dd.xlsx_parts(data)
        self.assertEqual([p[0] for p in parts], ["Change Orders", "Schedule"])
        self.assertEqual(parts[0][2][0], ["CO-002", "EXECUTED"])
        self.assertIn("EXECUTED", dd.digest("log.xlsx", data))


class TestTextFamily(unittest.TestCase):

    def test_eml_headers_and_body(self):
        text = dd.digest("mail.eml", EML.encode())
        self.assertIn("bianca@ocotillo.example", text)
        self.assertIn("118 min", text)

    def test_csv_rows_survive(self):
        text = dd.digest("calc.csv", b"metric,value\nlag_min,13\nlimit_min,11.8\n")
        self.assertIn("lag_min | 13", text)

    def test_digest_is_bounded(self):
        big = ("word " * 40000).encode()
        self.assertLess(len(dd.digest("big.txt", big, chars=1000)), 1400)

    def test_image_points_to_look(self):
        self.assertIn("look", dd.digest("sheet.png", b"\x89PNG\r\n\x1a\n"))


class TestCorpus(unittest.TestCase):

    def corpus(self):
        return dd.Corpus([
            ("Firm/QA/procedure.pdf", make_pdf(
                ["Validation Procedure", "The acceptance criterion is 0.10 D.",
                 "Report S, D, E and u_val in that order."])),
            ("Projects/041/checklist.docx", make_docx(
                ["Item 6 reviewer sign-off is open.",
                 "Item 2 through 5 remain open pending rework."])),
            ("Projects/041/change.log.xlsx", make_xlsx(
                {"Change Orders": [["CO-002", "mesh refinement"]]})),
            ("Firm/HR/billing.xlsx", make_xlsx(
                {"Billing": [["engineer", "hours"]]})),
            ("drawing.png", b""),
        ])

    def test_search_finds_the_right_document(self):
        c = self.corpus()
        hits = c.search("acceptance criterion")
        self.assertTrue(hits)
        self.assertEqual(hits[0][1], "Firm/QA/procedure.pdf")
        self.assertIn("0.10 D", hits[0][3])

    def test_search_is_compact(self):
        c = self.corpus()
        out = dd.render_hits(c.search("open item checklist"), len(c))
        self.assertLess(len(out), 3000)

    def test_no_match_is_explicit(self):
        c = self.corpus()
        self.assertEqual(c.search("hydraulic actuator"), [])
        self.assertIn("no match", dd.render_hits([], len(c)))

    def test_empty_corpus(self):
        c = dd.Corpus([])
        self.assertEqual(c.search("anything"), [])

    def test_corrupt_file_is_skipped_not_raises(self):
        c = dd.Corpus([("broken.docx", b"not a zip")])
        self.assertEqual(c.search("anything"), [])

    def test_inventory_lists_files_and_caps(self):
        c = self.corpus()
        inv = dd.inventory(c)
        self.assertIn("Firm/QA/procedure.pdf [pdf]", inv)
        self.assertIn("drawing.png [image: use look]", inv)
        self.assertNotIn("Billing", inv)  # content stays out of the prompt
        many = dd.Corpus([(f"f{i}.txt", b"x") for i in range(400)])
        self.assertLessEqual(len(dd.inventory(many, chars=600)), 700)
        self.assertIn("more files", dd.inventory(many, chars=600))

    def test_abstracts_carry_the_mail_subject(self):
        mail = (b"Date: Mon, 06 Jul 2026 09:14:00 -0400\n"
                b"Subject: Written Verification Required Before Permanent Work\n\n"
                b"Body line that must not win over the subject.\n")
        c = dd.Corpus([("Firm/Correspondence/20260706_directive.eml", mail),
                       ("Firm/QA/procedure.pdf", b"%PDF-1.4 stub")])
        heads = dd.abstracts(c)
        self.assertIn("20260706_directive.eml", heads)
        self.assertIn("Written Verification Required", heads)
        self.assertLessEqual(len(heads), 1700)
        self.assertNotIn("Written Verification", dd.inventory(c))


class TestServeWiring(unittest.TestCase):
    """The tools must be registered for both roles and dispatch without a model."""

    def setUp(self):
        os.environ.setdefault("MODEL_NAME", "test-model")
        os.environ.setdefault("OPENAI_API_KEY", "test")
        os.environ.setdefault("OPENAI_BASE_URL", "http://127.0.0.1:1/v1")
        # the VM's NO_PROXY holds [::1]-style entries httpx cannot parse
        for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
                    "http_proxy", "https_proxy", "all_proxy", "no_proxy"):
            os.environ.pop(key, None)
        sys.path.insert(0, os.path.dirname(HERE))
        import importlib
        self.serve = importlib.import_module("serve")

    def test_tools_registered(self):
        names = {t["function"]["name"] for t in self.serve.TOOLS}
        self.assertIn("search_docs", names)
        self.assertIn("digest_doc", names)
        ro = {t["function"]["name"] for t in self.serve.READ_ONLY}
        self.assertEqual(ro, {"bash", "read_file", "look", "search_docs", "digest_doc"})
        for t in self.serve.TOOLS + self.serve.READ_ONLY:
            self.assertEqual(t["function"]["parameters"]["required"],
                             list(t["function"]["parameters"]["properties"]))

    def test_dispatch_with_a_fake_session(self):
        import asyncio
        mod = self.serve

        class Fake:
            workdir = tempfile.mkdtemp()

            def __init__(self):
                self.files = {
                    "Firm/QA/procedure.pdf": make_pdf(["The acceptance criterion is 0.10 D."]),
                    "memo.docx": make_docx(["The lag is 13 min."]),
                }

            async def exec(self, command, timeout_sec=120):
                return {"exit_code": 0, "output": "".join(
                    f"{len(v)}\t./{k}\n" for k, v in self.files.items())}

            async def read_file(self, path):
                if path.startswith(self.workdir):
                    key = path[len(self.workdir):].lstrip("/")
                else:
                    key = path.lstrip("./")
                if key not in self.files:
                    raise mod.taskbridge.TaskError(f"no such file {path}")
                return self.files[key]

            async def log(self, text):
                pass

        fake = Fake()
        out, image = asyncio.run(mod.run_tool(
            fake, {"name": "search_docs", "arguments": '{"query": "acceptance criterion"}'}))
        self.assertIsNone(image)
        self.assertIn("Firm/QA/procedure.pdf", out)
        self.assertIn("0.10 D", out)

        out, _ = asyncio.run(mod.run_tool(
            fake, {"name": "digest_doc", "arguments": '{"path": "./memo.docx"}'}))
        self.assertIn("13 min", out)

        out, _ = asyncio.run(mod.run_tool(
            fake, {"name": "digest_doc", "arguments": '{"path": "missing.docx"}'}))
        self.assertTrue(out.startswith("error:"))

        # the index is built once per workdir
        self.assertIn(fake.workdir, mod._CORPORA)


class TestContract(unittest.TestCase):
    """The contract is parsed from the plan text; no model needed."""

    PLAN = """## Plan
Write output/submission.zip with seven files.

## Contract
R1: submission.zip holds exactly the seven files the task lists.
R2: every number carries its unit.
- R3: state that no run identifier is available.
R2: duplicate line is ignored.
"""

    def setUp(self):
        os.environ.setdefault("MODEL_NAME", "test-model")
        os.environ.setdefault("OPENAI_API_KEY", "test")
        os.environ.setdefault("OPENAI_BASE_URL", "http://127.0.0.1:1/v1")
        for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
                    "http_proxy", "https_proxy", "all_proxy", "no_proxy"):
            os.environ.pop(key, None)
        sys.path.insert(0, os.path.dirname(HERE))
        import importlib
        self.serve = importlib.import_module("serve")

    def test_items_parsed_and_deduped(self):
        items = self.serve.contract_items(self.PLAN)
        self.assertEqual([n for n, _ in items], [1, 2, 3])
        self.assertIn("seven files", items[0][1])
        self.assertTrue(items[2][1].startswith("state that no run"))

    def test_no_contract_section(self):
        self.assertEqual(self.serve.contract_items("just a plan"), [])
        self.assertEqual(self.serve.contract_items(""), [])

    def test_unanswered_items(self):
        items = self.serve.contract_items(self.PLAN)
        summary = "R1: output/submission.zip\nR3: n/a, the log has no id."
        self.assertEqual([n for n, _ in self.serve.unmet_items(summary, items)], [2])
        self.assertEqual(self.serve.unmet_items("", items), items)

    def test_block_round_trip(self):
        items = self.serve.contract_items(self.PLAN)
        block = self.serve.contract_block(items)
        self.assertIn("R1:", block)
        self.assertEqual(self.serve.contract_block([]), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
