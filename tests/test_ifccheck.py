"""Tests for ifccheck and stepread: the failures they must name, on
hand-written STEP files. Both modes are tested: the ifcopenshell walk where
the library is installed, and the STEP text scan where it is not, because the
serving image does not always carry it."""

import unittest

import ifccheck
import stepread

BODY = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION((''),'2;1');
FILE_NAME('t.ifc','2026',(''),(''),'','','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('0YvctVUKr0kugbFTf53O9L',$,'P',$,$,$,$,(#2),%s);
#2=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#4,$);
%s
#4=IFCAXIS2PLACEMENT3D(#6,$,$);
#6=IFCCARTESIANPOINT((0.,0.,0.));
ENDSEC;
END-ISO-10303-21;
"""
UNITS = "#3=IFCUNITASSIGNMENT((#5));\n#5=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);"
# a length unit that exists but is not the project's: the dev25 failure
ORPHAN = ("#3=IFCUNITASSIGNMENT((#7));\n#5=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);"
          "\n#7=IFCSIUNIT(*,.PLANEANGLEUNIT.,$,.RADIAN.);")
BUILDING = ("#8=IFCBUILDING('b',$,'B',$,$,$,$,$,$,$,$,$,$);\n"
            "#9=IFCRELAGGREGATES('r',$,$,$,#1,(#8));")


class TestTextScan(unittest.TestCase):

  def test_bytes_that_are_not_ifc_are_named(self):
    out = ifccheck._text_report("model.ifc", b"this is not a STEP file")
    self.assertIn("file:parse_error", out)

  def test_missing_length_unit_is_named(self):
    out = ifccheck._text_report("model.ifc", (BODY % ("$", "")).encode())
    self.assertIn("units:no_length_unit", out)
    self.assertIn("parses as IFC4", out)
    self.assertIn("file:no_buildings", out)

  def test_a_unit_outside_the_assignment_does_not_count(self):
    out = ifccheck._text_report("model.ifc", (BODY % ("#3", ORPHAN)).encode())
    self.assertIn("units:no_length_unit", out)

  def test_si_metre_passes_the_unit_rule(self):
    out = ifccheck._text_report("model.ifc", (BODY % ("#3", UNITS)).encode())
    self.assertIn("length unit SI none METRE", out)
    self.assertNotIn("units:", out)

  def test_a_prefixed_metre_is_rejected(self):
    milli = ("#3=IFCUNITASSIGNMENT((#5));\n"
             "#5=IFCSIUNIT(*,.LENGTHUNIT.,.MILLI.,.METRE.);")
    out = ifccheck._text_report("model.ifc", (BODY % ("#3", milli)).encode())
    self.assertIn("units:not_metre", out)

  def test_buildings_and_storeys_are_counted(self):
    out = ifccheck._text_report(
        "model.ifc", (BODY % ("#3", UNITS + "\n" + BUILDING)).encode())
    self.assertIn("buildings: 1", out)

  def test_report_counts_its_failures(self):
    out = ifccheck._text_report("model.ifc", (BODY % ("$", "")).encode())
    self.assertRegex(out, r"--- \d+ FAIL, \d+ WARN")


@unittest.skipIf(ifccheck.ifcopenshell is None,
                 "ifcopenshell not installed: schema walk unavailable here")
class TestSchemaWalk(unittest.TestCase):

  def test_bytes_that_are_not_ifc_are_named(self):
    out = ifccheck.check("model.ifc", b"this is not a STEP file")
    self.assertIn("file:parse_error", out)

  def test_missing_length_unit_is_named(self):
    out = ifccheck.check("model.ifc", (BODY % ("$", "")).encode())
    self.assertIn("units:no_length_unit", out)
    self.assertIn("parses as IFC4", out)
    self.assertIn("file:no_buildings", out)

  def test_si_metre_passes_the_unit_rule(self):
    out = ifccheck.check("model.ifc", (BODY % ("#3", UNITS)).encode())
    self.assertIn("length unit SI none METRE", out)
    self.assertNotIn("units:", out)

  def test_report_counts_its_failures(self):
    out = ifccheck.check("model.ifc", (BODY % ("$", "")).encode())
    self.assertRegex(out, r"--- \d+ FAIL, \d+ WARN")


class TestStepRead(unittest.TestCase):

  def test_nested_parens_and_quoted_commas_stay_together(self):
    args = stepread._split_args("'a,b',(#1,#2),(3.,(4.,5.)),$")
    self.assertEqual(args, ["'a,b'", "(#1,#2)", "(3.,(4.,5.))", "$"])

  def test_statements_are_keyed_by_id(self):
    text = "DATA;\n#1=IFCPROJECT('a',$,'P');\n#2=IFCSITE('b');\nENDSEC;"
    got = stepread.statements(text)
    self.assertEqual(got["#1"][0], "IFCPROJECT")
    self.assertEqual(stepread.string(got["#1"][1][2]), "P")
    self.assertEqual(set(got), {"#1", "#2"})

  def test_string_ignores_the_null_marker(self):
    self.assertEqual(stepread.string("$"), "")
    self.assertEqual(stepread.string("'x'"), "x")


class TestProgram(unittest.TestCase):
  """min_area / aspect_max / min_gfa_m2 measured, never assumed."""

  def setUp(self):
    try:
      import test_footprint as fx
    except ImportError:  # when the package is imported rather than discovered
      from . import test_footprint as fx
    self.fx = fx
    self.st = stepread.statements(fx.HEAD + fx.BODY + fx.TAIL)

  def test_short_footprint_and_wrong_aspect_are_both_named(self):
    view = {"program": [{"id": "A", "min_area_m2": 1e6, "aspect_max": 0.5}]}
    text = ifccheck.render(ifccheck._program_findings(self.st, view))
    self.assertIn("area:min", text)
    self.assertIn("aspect:max", text)

  def test_a_satisfied_program_passes(self):
    view = {"program": [{"id": "A", "min_area_m2": 1}]}
    text = ifccheck.render(ifccheck._program_findings(self.st, view))
    self.assertIn("area:min - all 1 program buildings", text)
    self.assertNotIn("[FAIL]", text)

  def test_gfa_is_area_times_storeys(self):
    st = stepread.statements(
        self.fx.HEAD + self.fx.BODY
        + "#70=IFCBUILDINGSTOREY('y0',$,'S1',$,$,$,$,$,$,0.);\n"
        + "#71=IFCBUILDINGSTOREY('y1',$,'S2',$,$,$,$,$,$,4.5);\n"
        + "#72=IFCRELAGGREGATES('r7',$,$,$,#10,(#70,#71));\n"
        + self.fx.TAIL)
    view = {"program": [{"id": "A", "min_gfa_m2": 2e6}]}
    text = ifccheck.render(ifccheck._program_findings(st, view))
    self.assertIn("gfa:min", text)
    self.assertIn("x 2 storeys", text)

  def test_building_without_storeys_reads_gfa_zero(self):
    view = {"program": [{"id": "A", "min_gfa_m2": 1}]}
    text = ifccheck.render(ifccheck._program_findings(self.st, view))
    self.assertIn("no IfcBuildingStorey", text)

  def test_unrelated_ids_do_not_become_missing_buildings(self):
    view = {"program": [{"id": "EX_DH1", "min_area_m2": 10}]}
    out = ifccheck._program_findings(self.st, view)
    self.assertEqual(len(out), 1)
    self.assertIn("not applied", out[0][1])

  def test_task_view_is_found_beside_the_submission(self):
    import json
    import os
    import tempfile
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "submission"))
    with open(os.path.join(d, "agent_view.json"), "w") as fh:
      json.dump({"program": [{"id": "A", "min_area_m2": 1}]}, fh)
    got = ifccheck._task_view(os.path.join(d, "submission", "model.ifc"))
    self.assertIsNotNone(got)
    self.assertEqual((got or {}).get("program")[0]["id"], "A")

  def test_no_task_view_means_no_program_checks(self):
    import os
    import tempfile
    d = tempfile.mkdtemp()
    self.assertIsNone(ifccheck._task_view(os.path.join(d, "model.ifc")))
