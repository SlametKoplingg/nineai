"""Tests for the deliverable gate: the file a task names must exist.

The gate exists because a run that names a deliverable and never writes it
scores exactly zero, whatever the engineering was worth. These tests pin the
extraction (only sentences that ask for a file), the world-path mapping and the
existence check; they never touch a real task.
"""

import os
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for _var in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
             "http_proxy", "https_proxy", "all_proxy", "no_proxy"):
    os.environ.pop(_var, None)  # the VM sets no_proxy=[::1], which httpx rejects
os.environ.setdefault("MODEL_NAME", "test-model")  # serve reads it at import
os.environ.setdefault("OPENAI_API_KEY", "test-key")  # the SDK client refuses to build
os.environ.setdefault("OPENAI_BASE_URL", "http://127.0.0.1:9/v1")

import serve  # noqa: E402


class DeliverableGap(unittest.TestCase):
    """`deliverable_gap` finds the missing artefact the instruction asks for."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="ple-gate-")
        self.session = types.SimpleNamespace(workdir=self.root)

    def touch(self, rel, body="x"):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(body)

    def test_extracts_the_submission_path(self):
        task = "Place your submission at output/submission.zip when done."
        self.assertEqual(
            serve.deliverable_gap(self.session, task), "output/submission.zip"
        )

    def test_present_file_is_not_a_gap(self):
        self.touch("output/submission.zip")
        task = "Place your submission at output/submission.zip when done."
        self.assertEqual(serve.deliverable_gap(self.session, task), "")

    def test_first_missing_path_wins(self):
        self.touch("output/report.md")
        task = "Write output/report.md and output/solution.py."
        self.assertEqual(
            serve.deliverable_gap(self.session, task), "output/solution.py"
        )

    def test_nested_paths_and_other_extensions(self):
        self.touch("output/build/best.pkl")
        task = "Produce output/build/calc.xlsx and output/drawing.dxf."
        self.assertEqual(
            serve.deliverable_gap(self.session, task), "output/build/calc.xlsx"
        )

    def test_absolute_filesystem_path_maps_into_the_world(self):
        task = "Save it as /filesystem/Corwyn_PTO_Memo.docx."
        self.assertEqual(
            serve.deliverable_gap(self.session, task),
            "/filesystem/Corwyn_PTO_Memo.docx",
        )
        self.touch("Corwyn_PTO_Memo.docx")
        self.assertEqual(serve.deliverable_gap(self.session, task), "")

    def test_absolute_app_files_path_maps_into_the_world(self):
        task = "Write the answer to /app/files/solution.py."
        self.assertEqual(
            serve.deliverable_gap(self.session, task), "/app/files/solution.py"
        )

    def test_input_filenames_are_not_deliverables(self):
        task = (
            "The record holds PXA-2023-0412_Elmsworth.pdf and "
            "PXA-2025-0231_Stated_480kW.pdf. Read them first."
        )
        self.assertEqual(serve.deliverable_gap(self.session, task), "")

    def test_no_mention_is_no_gap(self):
        self.assertEqual(serve.deliverable_gap(self.session, "Just answer."), "")

    def test_empty_instruction(self):
        self.assertEqual(serve.deliverable_gap(self.session, ""), "")
        self.assertEqual(serve.deliverable_gap(self.session, None), "")

    def test_duplicate_mentions_do_not_false_positive(self):
        self.touch("output/submission.zip")
        task = (
            "Place output/submission.zip. Write output/submission.zip again."
        )
        self.assertEqual(serve.deliverable_gap(self.session, task), "")

    def test_trailing_punctuation_is_stripped(self):
        task = "Deliver the memo as output/memo.docx."
        self.assertEqual(serve.deliverable_gap(self.session, task), "output/memo.docx")

    def test_extension_list_covers_the_dev_set(self):
        for name in (
            "output/solution.py",
            "output/submission.zip",
            "output/report.docx",
            "output/memo.md",
            "output/takeoff.xlsx",
            "output/model.ifc",
            "output/plan.dxf",
            "output/ans.json",
        ):
            self.assertTrue(serve.DELIVERABLE.fullmatch(name), name)

    def test_untouched_stub_is_a_gap(self):
        # data-center-site-model shipped a 3 KiB `submission/model.ifc` stub; the
        # run never rewrote it and was graded `no submission` although the file
        # existed, so existence alone cannot be the test.
        self.touch("submission/model.ifc", "ISO-10303-21; stub")
        task = "Your deliverable is submission/model.ifc."
        self.assertEqual(serve.deliverable_gap(self.session, task), "")
        stubs = serve.stub_files(self.session, task)
        self.assertIn("submission/model.ifc", stubs)
        self.assertEqual(
            serve.deliverable_gap(self.session, task, stubs),
            "submission/model.ifc",
        )

    def test_rewritten_stub_is_not_a_gap(self):
        self.touch("submission/model.ifc", "ISO-10303-21; stub")
        task = "Your deliverable is submission/model.ifc."
        stubs = serve.stub_files(self.session, task)
        self.touch("submission/model.ifc", "ISO-10303-21; the real model")
        self.assertEqual(serve.deliverable_gap(self.session, task, stubs), "")

    def test_large_existing_file_is_not_a_stub(self):
        self.touch("output/data.xlsx", "x" * 5000)
        task = "Produce output/data.xlsx."
        self.assertEqual(serve.stub_files(self.session, task), {})
        self.assertEqual(serve.deliverable_gap(self.session, task), "")

    def test_brief_file_supplies_a_deliverable_the_instruction_omits(self):
        # Frontier tasks pass "see task ..." as the instruction and keep the
        # specification in Task.md.
        self.touch("Task.md", "Your deliverable is submission/model.ifc.")
        self.touch("submission/model.ifc", "ISO-10303-21; stub")
        self.assertEqual(serve.deliverable_paths(self.session, "see task"), [])
        text = "see task\n" + serve.brief_text(self.session)
        self.assertIn("submission/model.ifc", serve.deliverable_paths(self.session, text))
        stubs = serve.stub_files(self.session, text)
        self.assertEqual(
            serve.deliverable_gap(self.session, text, stubs), "submission/model.ifc"
        )


class IfcStubGate(unittest.TestCase):
    """An .ifc that is the task's own stub, unchanged, is a rejection.

    The gate used to skip untouched stubs in silence ("not delivered yet"),
    which meant a run that shipped the stub and a run whose model the checker
    rejected read the same in the log: nothing. Six of the eighteen runs in the
    census shipped the stub (and every 0.000 arm since then did the same), and
    the census that found it was an offline script, not the verifier. The gate
    now says so at the point where the worker can still act.
    """

    STUB = ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION((''),'2;1');\n"
            "FILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;\n")

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="ple-ifcgate-")
        self.session = types.SimpleNamespace(workdir=self.root)

    def write(self, body):
        path = os.path.join(self.root, "submission", "model.ifc")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(body)
        return path

    def test_untouched_stub_is_named(self):
        path = self.write(self.STUB)
        stubs = {"submission/model.ifc": serve.fingerprint(path)}
        got = serve.ifc_gaps(self.session, stubs)
        self.assertEqual([rel for rel, _ in got], ["submission/model.ifc"])
        self.assertIn("file:unchanged_stub", " ".join(got[0][1]))

    def test_rewritten_file_is_checked_not_called_a_stub(self):
        path = self.write(self.STUB)
        stubs = {"submission/model.ifc": serve.fingerprint(path)}
        self.write(self.STUB.replace("ENDSEC;\nDATA;", "ENDSEC;\nDATA;\n#1=IFCPROJECT('a');"))
        got = serve.ifc_gaps(self.session, stubs)
        text = " ".join(line for _, lines in got for line in lines)
        self.assertNotIn("unchanged_stub", text)
        self.assertIn("file:no_buildings", text)


if __name__ == "__main__":
    unittest.main()
