"""Offline tests for tools/digest.py and tools/lookup.py.

No model, no network, no new packages -- stdlib unittest only. The vision
answers used here are HAND-WRITTEN synthetic values (clearly labelled),
never numbers copied from any reference solution: they only exercise the
merge/validate/lookup machinery.

Run:
    python3 -m unittest discover -s tools -v
"""

import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import digest as digest_mod
import lookup as lookup_mod

TASK_DIR = os.path.expanduser(
    "~/workspace/ple-hackathon/dataset/tasks/data-hall-mep-routing")
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
CANARY = os.path.join(TASK_DIR, "tests", "canary", "solution.py")

# --- Synthetic vision answers (hand-made test data, NOT drawing values) ---
SAMPLE_VISION = {
    "A-101": {
        "hall.length_mm": 27000,
        "hall.width_mm": 21000,
        "hall.cabinet_count": 128,
        "rows": [
            {"id": "R1", "axis": "x", "start_mm": [1000, 2000],
             "end_mm": [1000, 18000], "cabinets": 64, "facing": "north"},
            {"id": "R2", "axis": "x", "start_mm": [3000, 2000],
             "end_mm": [3000, 18000], "cabinets": 64, "facing": "south"},
        ],
        "columns": [{"id": "C1", "x_mm": 500, "y_mm": 500,
                     "size_mm": [400, 400]}],
        "crahs": [{"id": "CRAH-1", "x_mm": 1000, "y_mm": 20000}],
        "pdus": [{"id": "PDU-1", "x_mm": 5000, "y_mm": 1000}],
    },
    "A-301": {
        "hall.clear_height_mm": 3600,
        "plenum.overhead_mm": 600,
        "plenum.underfloor_mm": 600,
        "services.tray.elevation_mm": 3200,
        "services.busway.elevation_mm": 3000,
        "services.chw.elevation_mm": 3400,
    },
    "A-601": {
        "cabinets.width_mm": 600,
        "cabinets.depth_mm": 1200,
        "cabinets.height_mm": 2200,
        "cabinets.types": ["rack"],
    },
    "A-602": {
        "containment.width_mm": 2400,
        "containment.height_mm": 2500,
        "pathway.tray_width_mm": 300,
        "pathway.busway_width_mm": 200,
        "supports.max_spacing_mm": 2000,
    },
    "M-101": {
        "services.chw.entry_mm": [0, 10500],
        "services.chw.pipe_od_mm": 60,
        "services.chw.crah_connections": ["CRAH-1"],
    },
    "E-101": {
        "services.busway.entry_mm": [0, 1000],
        "services.busway.width_mm": 200,
        "services.tray.entry_mm": [0, 2000],
        "services.tray.width_mm": 300,
    },
    "F-101": {
        "sprinklers": [
            {"id": "S1", "x_mm": 2000, "y_mm": 2000, "deflector_mm": 3300},
            {"id": "S2", "x_mm": 4000, "y_mm": 2000, "deflector_mm": 3300},
        ],
    },
}


def sample_digest():
    """A digest with all seven sample visions merged (synthetic data)."""
    d = digest_mod.empty_digest(TASK_DIR)
    for sheet, vision in SAMPLE_VISION.items():
        digest_mod.merge_vision(d, vision, sheet)
    return d


def _top_level_names(path):
    """Top-level function/class names defined in a Python file."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    return {
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef))
    }


class DigestTests(unittest.TestCase):
    def test_png_info_real_file(self):
        info = digest_mod.png_info(
            os.path.join(TASK_DIR, "environment", "filesystem",
                         "dc_model__hall_seed000_d000__mep_routing",
                         "input", "A-101.png"))
        self.assertEqual((info["width_px"], info["height_px"]),
                         (1600, 1100))
        self.assertGreater(info["size_bytes"], 100000)

    def test_png_info_rejects_non_png(self):
        with tempfile.NamedTemporaryFile("w", suffix=".png",
                                         delete=False) as fh:
            fh.write("not a png")
            name = fh.name
        try:
            with self.assertRaises(digest_mod.DigestError):
                digest_mod.png_info(name)
        finally:
            os.unlink(name)

    def test_task_toml_parses(self):
        import tomllib
        with open(os.path.join(TASK_DIR, "task.toml"), "rb") as fh:
            data = tomllib.load(fh)
        self.assertEqual(data["task"]["name"],
                         "ple/data-hall-mep-routing")
        self.assertEqual(data["metadata"]["grading"], "checks")
        self.assertEqual(data["agent"]["timeout_sec"], 21600)
        self.assertEqual(data["verifier"]["timeout_sec"], 1800.0)

    def test_init_real_task_dir(self):
        d = digest_mod.empty_digest(TASK_DIR)
        self.assertEqual(d["schema_version"], digest_mod.SCHEMA_VERSION)
        self.assertEqual(len(d["sheets"]), 7)
        for sheet in digest_mod.SHEETS:
            self.assertEqual(d["sheets"][sheet]["status"], "pending_vision")
        # Rules come from instruction.md, not from drawings.
        self.assertEqual(
            d["rules"]["tray_busway_separation_mm"]["value"], 300)
        self.assertEqual(d["rules"]["clash_tolerance_mm"]["value"], 2)
        errors, warnings = digest_mod.validate_digest(d)
        self.assertEqual(errors, [])
        self.assertTrue(any("not yet read by vision" in w for w in warnings))

    def test_merge_sample_vision_validates_complete(self):
        d = sample_digest()
        errors, warnings = digest_mod.validate_digest(d)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        self.assertEqual(d["hall"]["length_mm"], 27000)
        self.assertEqual(d["provenance"]["hall.length_mm"]["sheet"], "A-101")

    def test_merge_rejects_out_of_range(self):
        d = digest_mod.empty_digest(TASK_DIR)
        bad = dict(SAMPLE_VISION["A-101"])
        bad["hall.length_mm"] = 999999
        with self.assertRaises(digest_mod.DigestError):
            digest_mod.merge_vision(d, bad, "A-101")
        self.assertNotIn("length_mm", d["hall"])  # failed merge changes nothing

    def test_merge_rejects_unknown_key(self):
        d = digest_mod.empty_digest(TASK_DIR)
        bad = {"hall.length_mm": 27000, "secret_answer": 42}
        with self.assertRaises(digest_mod.DigestError):
            digest_mod.merge_vision(d, bad, "A-101")

    def test_merge_rejects_wrong_type(self):
        d = digest_mod.empty_digest(TASK_DIR)
        bad = {"hall.length_mm": "27000"}
        with self.assertRaises(digest_mod.DigestError):
            digest_mod.merge_vision(d, bad, "A-101")

    def test_vision_extract_is_a_stub(self):
        with self.assertRaises(digest_mod.VisionNotAvailable):
            digest_mod.vision_extract("A-101", "/nonexistent/A-101.png")

    def test_prompt_names_the_sheet_and_units(self):
        prompt = digest_mod.vision_prompt("A-101")
        self.assertIn("A-101", prompt)
        self.assertIn("millimetres", prompt)
        self.assertIn("never guess", prompt)
        self.assertIn("hall.length_mm", prompt)

    def test_render_contains_numbers_and_sources(self):
        text = digest_mod.render_text(sample_digest())
        self.assertIn("27000", text)
        self.assertIn("300 mm", text)   # tray-busway rule
        self.assertIn("2600 mm", text)  # headroom rule
        self.assertIn("A-101", text)


class LookupTests(unittest.TestCase):
    def test_rule_lookup_indonesian(self):
        matches, _ = lookup_mod.lookup(
            sample_digest(), "berapa separasi tray busway")
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].value, 300)
        self.assertEqual(matches[0].source, "instruction.md")

    def test_rule_lookup_english(self):
        matches, _ = lookup_mod.lookup(sample_digest(), "clash tolerance")
        self.assertTrue(any(m.value == 2 for m in matches))

    def test_hall_width_lookup(self):
        matches, _ = lookup_mod.lookup(sample_digest(), "berapa lebar hall")
        self.assertTrue(any(m.key == "hall.width_mm" and m.value == 21000
                            for m in matches))

    def test_row_lookup_by_ordinal(self):
        matches, _ = lookup_mod.lookup(sample_digest(), "row 2")
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].value["cabinets"], 64)
        self.assertEqual(matches[0].value["start_mm"], [3000, 2000])

    def test_row_lookup_indonesian(self):
        matches, _ = lookup_mod.lookup(sample_digest(), "koordinat baris 1")
        self.assertTrue(any(m.key == "row R1" for m in matches))

    def test_service_entry_lookup(self):
        matches, _ = lookup_mod.lookup(sample_digest(), "chw entry")
        self.assertTrue(any(m.value == [0, 10500] for m in matches))

    def test_no_match_suggests_keys(self):
        _m, suggestions = lookup_mod.lookup(sample_digest(), "koordinat unicorn")
        self.assertEqual(_m, [])
        self.assertTrue(len(suggestions) >= 1)

    def test_list_covers_rules_and_rows(self):
        keys = [e.key for e in lookup_mod.build_index(sample_digest())]
        self.assertIn("tray_busway_separation_mm", keys)
        self.assertIn("row R1", keys)
        self.assertIn("row R2", keys)
        self.assertIn("services.chw.entry_mm", keys)


class ContaminationTests(unittest.TestCase):
    # Names so generic that sharing them proves nothing.
    ALLOWLIST = {"main"}

    def test_no_canary_identifiers_in_tools(self):
        """No top-level function/class name from the reference solution
        appears in the tools (excluding generic names)."""
        if not os.path.isfile(CANARY):
            self.skipTest("reference solution not present")
        canary_names = _top_level_names(CANARY)
        for fname in ("digest.py", "lookup.py", "test_tools.py"):
            ours = _top_level_names(os.path.join(TOOLS_DIR, fname))
            overlap = (ours & canary_names) - self.ALLOWLIST
            self.assertEqual(
                overlap, set(),
                f"{fname} shares identifiers with the reference solution: "
                f"{sorted(overlap)}")

    def test_no_forbidden_import_in_tools(self):
        """The tools never import the IFC-building library: they only
        handle text/JSON digests, so any such import would be contamination
        (or dead weight in the agent container)."""
        banned = "ifco" + "penshell"  # kept out of the source as one literal
        for fname in os.listdir(TOOLS_DIR):
            if not fname.endswith(".py"):
                continue
            with open(os.path.join(TOOLS_DIR, fname),
                      encoding="utf-8") as fh:
                for lineno, line in enumerate(fh, start=1):
                    self.assertNotIn(
                        banned, line,
                        f"{fname}:{lineno} mentions the IFC library")


class CliTests(unittest.TestCase):
    def test_cli_init_validate_lookup_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            digest_path = os.path.join(tmp, "digest.json")
            run = subprocess.run(
                [sys.executable, os.path.join(TOOLS_DIR, "digest.py"),
                 "init", "--task-dir", TASK_DIR, "--out", digest_path],
                capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("7/7 sheets found", run.stdout)
            run = subprocess.run(
                [sys.executable, os.path.join(TOOLS_DIR, "digest.py"),
                 "validate", "--digest", digest_path],
                capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)  # warnings only
            run = subprocess.run(
                [sys.executable, os.path.join(TOOLS_DIR, "lookup.py"),
                 "--digest", digest_path, "tray busway separation"],
                capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("300 mm", run.stdout)

    def test_cli_lookup_missing_value_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            digest_path = os.path.join(tmp, "digest.json")
            subprocess.run(
                [sys.executable, os.path.join(TOOLS_DIR, "digest.py"),
                 "init", "--task-dir", TASK_DIR, "--out", digest_path],
                check=True, capture_output=True)
            run = subprocess.run(
                [sys.executable, os.path.join(TOOLS_DIR, "lookup.py"),
                 "--digest", digest_path, "hall length"],
                capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("not yet extracted", run.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
