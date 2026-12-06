"""footprint.py against hand-written polygons and hand-written STEP.

The STEP fixture is the shape the DCD tasks actually ship: a building whose
Body is an IfcExtrudedAreaSolid swept from an IfcArbitraryClosedProfileDef
whose OuterCurve is an IfcIndexedPolyCurve over an IfcCartesianPointList2D,
with absolute site coordinates in the point list and no IfcLocalPlacement.
"""

import unittest

import footprint
import stepread

HEAD = ("ISO-10303-21;\nHEADER;\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n")
TAIL = "ENDSEC;\nEND-ISO-10303-21;\n"

# #10 square 0..10, #20 square 5..15 (overlaps #10), #30 square 10..20
# (touches #10 along x=10, must NOT count), #40 a room inside #10.
BODY = (
    "#10=IFCBUILDING('g1',$,'A',$,$,$,#11,$);\n"
    "#11=IFCPRODUCTDEFINITIONSHAPE($,$,(#12));\n"
    "#12=IFCSHAPEREPRESENTATION($,'Body','SweptSolid',(#13));\n"
    "#13=IFCEXTRUDEDAREASOLID(#14,#18,#19,4.);\n"
    "#14=IFCARBITRARYCLOSEDPROFILEDEF(.AREA.,$,#15);\n"
    "#15=IFCINDEXEDPOLYCURVE(#16,(IFCLINEINDEX((1,2,3,4,5))),$);\n"
    "#16=IFCCARTESIANPOINTLIST2D(((0.,0.),(10.,0.),(10.,10.),(0.,10.),(0.,0.)));\n"
    "#18=IFCAXIS2PLACEMENT3D(#1,$,$);\n"
    "#19=IFCDIRECTION((0.,0.,1.));\n"
    "#20=IFCBUILDING('g2',$,'B',$,$,$,#21,$);\n"
    "#21=IFCPRODUCTDEFINITIONSHAPE($,$,(#22));\n"
    "#22=IFCSHAPEREPRESENTATION($,'Body','SweptSolid',(#23));\n"
    "#23=IFCEXTRUDEDAREASOLID(#24,#18,#19,4.);\n"
    "#24=IFCARBITRARYCLOSEDPROFILEDEF(.AREA.,$,#25);\n"
    "#25=IFCINDEXEDPOLYCURVE(#26,(IFCLINEINDEX((1,2,3,4,5))),$);\n"
    "#26=IFCCARTESIANPOINTLIST2D(((5.,5.),(15.,5.),(15.,15.),(5.,15.),(5.,5.)));\n"
    "#30=IFCBUILDING('g3',$,'C',$,$,$,#31,$);\n"
    "#31=IFCPRODUCTDEFINITIONSHAPE($,$,(#32));\n"
    "#32=IFCSHAPEREPRESENTATION($,'Body','SweptSolid',(#33));\n"
    "#33=IFCEXTRUDEDAREASOLID(#34,#18,#19,4.);\n"
    "#34=IFCARBITRARYCLOSEDPROFILEDEF(.AREA.,$,#35);\n"
    "#35=IFCINDEXEDPOLYCURVE(#36,(IFCLINEINDEX((1,2,3,4,5))),$);\n"
    "#36=IFCCARTESIANPOINTLIST2D(((10.,0.),(20.,0.),(20.,10.),(10.,10.),(10.,0.)));\n"
    "#40=IFCBUILDING('g4',$,'D',$,$,$,#41,$);\n"
    "#41=IFCPRODUCTDEFINITIONSHAPE($,$,(#42));\n"
    "#42=IFCSHAPEREPRESENTATION($,'Body','SweptSolid',(#43));\n"
    "#43=IFCEXTRUDEDAREASOLID(#44,#18,#19,3.);\n"
    "#44=IFCARBITRARYCLOSEDPROFILEDEF(.AREA.,$,#45);\n"
    "#45=IFCINDEXEDPOLYCURVE(#46,(IFCLINEINDEX((1,2,3,4,5))),$);\n"
    "#46=IFCCARTESIANPOINTLIST2D(((2.,2.),(4.,2.),(4.,4.),(2.,4.),(2.,2.)));\n"
    "#50=IFCBUILDING('g5',$,'E',$,$,$,$);\n"
)

SQ = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]


class TestPolygons(unittest.TestCase):

  def test_parse_returns_pairs_of_floats(self):
    got = footprint._nums("((1.5,-2.),(3.,4.25))")
    self.assertEqual(got, [(1.5, -2.0), (3.0, 4.25)])

  def test_parse_ignores_junk(self):
    self.assertEqual(footprint._nums("()"), [])
    self.assertEqual(footprint._nums("((a,b))"), [])

  def test_overlap_of_offset_squares(self):
    other = [(5.0, 5.0), (15.0, 5.0), (15.0, 15.0), (5.0, 15.0)]
    self.assertTrue(footprint.overlaps(SQ, other))

  def test_shared_edge_is_not_an_overlap(self):
    other = [(10.0, 0.0), (20.0, 0.0), (20.0, 10.0), (10.0, 10.0)]
    self.assertFalse(footprint.overlaps(SQ, other))

  def test_disjoint(self):
    other = [(20.0, 20.0), (25.0, 20.0), (25.0, 25.0), (20.0, 25.0)]
    self.assertFalse(footprint.overlaps(SQ, other))

  def test_contained_is_an_overlap(self):
    inner = [(2.0, 2.0), (4.0, 2.0), (4.0, 4.0), (2.0, 4.0)]
    self.assertTrue(footprint.overlaps(SQ, inner))
    self.assertTrue(footprint.overlaps(inner, SQ))

  def test_inside_rejects_boundary_point(self):
    self.assertFalse(footprint.inside((0.0, 5.0), SQ))
    self.assertTrue(footprint.inside((0.5, 5.0), SQ))

  def test_l_shape_is_concave_not_a_rectangle(self):
    # an L whose bounding box would swallow the square below its notch
    ell = [(0.0, 0.0), (10.0, 0.0), (10.0, 4.0), (4.0, 4.0), (4.0, 10.0),
           (0.0, 10.0)]
    notch = [(5.0, 5.0), (9.0, 5.0), (9.0, 9.0), (5.0, 9.0)]
    self.assertFalse(footprint.overlaps(ell, notch))


class TestStepScan(unittest.TestCase):

  def setUp(self):
    self.st = stepread.statements(HEAD + BODY + TAIL)

  def test_footprints_are_read_with_names(self):
    good, bad = footprint.find(self.st)
    names = [n for n, _ in good]
    self.assertEqual(names, ["A", "B", "C", "D"])
    self.assertEqual([n for n, _ in bad], ["E"])

  def test_unread_building_says_why(self):
    _, bad = footprint.find(self.st)
    self.assertEqual(bad[0][1], "no representation")

  def test_closing_point_is_dropped(self):
    good, _ = footprint.find(self.st)
    poly = dict(good)["A"]
    self.assertEqual(len(poly), 4)
    self.assertNotEqual(poly[0], poly[-1])

  def test_collisions_name_the_pair(self):
    hits, _ = footprint.collisions(self.st)
    self.assertIn(("A", "B"), hits)
    self.assertIn(("A", "D"), hits)
    # B (5..15) and C (10..20 x 0..10) share the 10..15 / 5..10 corner
    self.assertIn(("B", "C"), hits)
    self.assertNotIn(("A", "C"), hits)      # they only touch at x = 10
    self.assertNotIn(("B", "D"), hits)      # D sits inside A, not B
    self.assertNotIn(("D", "C"), hits)

  def test_rectangle_profile_profile(self):
    st = stepread.statements(
        HEAD + "#1=IFCBUILDING('g',$,'R',$,$,$,#2,$);\n"
        "#2=IFCPRODUCTDEFINITIONSHAPE($,$,(#3));\n"
        "#3=IFCSHAPEREPRESENTATION($,'Body','SweptSolid',(#4));\n"
        "#4=IFCEXTRUDEDAREASOLID(#5,#6,$,2.);\n"
        "#5=IFCRECTANGLEPROFILEDEF(.AREA.,$,#7,4.,6.);\n" + TAIL)
    poly, why = footprint.footprint(st, st["#1"])
    self.assertIsNotNone(poly, why)
    xs = sorted(p[0] for p in poly)
    ys = sorted(p[1] for p in poly)
    self.assertEqual((xs[0], xs[-1]), (-2.0, 2.0))
    self.assertEqual((ys[0], ys[-1]), (-3.0, 3.0))


NETS = (
    "#60=IFCPROPERTYSET('p2',$,'DCD_Networks',$,(#61));\n"
    "#61=IFCPROPERTYSINGLEVALUE('json',$,IFCTEXT(''{\"networks\":"
    "[{\"id\":\"RD1\",\"type\":\"road\",\"geom\":[[-5.0,5.0],[15.0,5.0]],"
    "\"width_m\":6.0},"
    "{\"id\":\"RD2\",\"type\":\"road\",\"geom\":[[0.0,40.0],[40.0,40.0]],"
    "\"width_m\":4.0},"
    "{\"id\":\"MV1\",\"type\":\"mv_cable\",\"geom\":[[0.0,0.0],[20.0,20.0]],"
    "\"width_m\":1.0}]}'')" + ",$);\n"
)


class TestNetworks(unittest.TestCase):

  def setUp(self):
    # only building A (#10, the 0..10 square) needs a road to cross it
    body = "\n".join(ln for ln in BODY.splitlines()
                     if not ln.startswith(("#20=", "#21=", "#22=", "#23=",
                                           "#24=", "#25=", "#26=", "#30=",
                                           "#31=", "#32=", "#33=", "#34=",
                                           "#35=", "#36=", "#40=", "#41=",
                                           "#42=", "#43=", "#44=", "#45=",
                                           "#46=", "#50=")))
    self.st = stepread.statements(HEAD + body + NETS + TAIL)

  def test_networks_parsed_from_the_site_pset(self):
    nets = footprint.networks(self.st)
    self.assertEqual(sorted(nets), ["MV1", "RD1", "RD2"])
    self.assertEqual(nets["RD1"]["type"], "road")
    self.assertEqual(nets["RD1"]["geom"], [(-5.0, 5.0), (15.0, 5.0)])
    self.assertEqual(nets["RD1"]["width"], 6.0)

  def test_road_through_a_building_is_a_crossing(self):
    cross, _ = footprint.road_conflicts(self.st)
    self.assertIn(("RD1", "A"), cross)

  def test_cable_may_run_into_a_building(self):
    cross, _ = footprint.road_conflicts(self.st)
    self.assertNotIn(("MV1", "A"), cross)

  def test_road_that_misses_is_clean(self):
    cross, narrow = footprint.road_conflicts(self.st)
    self.assertNotIn(("RD2", "A"), cross)
    self.assertEqual([n for n in narrow if n[0] == "RD2"], [])

  def test_narrow_pass_is_reported_with_the_gap(self):
    poly = [(30.0, 0.0), (40.0, 0.0), (40.0, 10.0), (30.0, 10.0)]
    nets = {"RDX": {"type": "road", "geom": [(25.0, 5.0), (28.0, 5.0)],
                    "width": 6.0}}
    st = stepread.statements(HEAD + BODY + TAIL)
    st = dict(st)
    orig = footprint.networks
    footprint.networks = lambda _st: nets
    try:
      cross, narrow = footprint.road_conflicts(st, buildings=[("X", poly)])
    finally:
      footprint.networks = orig
    self.assertEqual(cross, [])
    self.assertEqual(len(narrow), 1)
    self.assertAlmostEqual(narrow[0][2], 2.0)


class TestMeasures(unittest.TestCase):
  """The numbers the program block is graded on: area, aspect, storeys."""

  def setUp(self):
    self.st = stepread.statements(HEAD + BODY + TAIL)

  def test_area_of_a_square(self):
    self.assertAlmostEqual(footprint.area([(0, 0), (10, 0), (10, 10),
                                           (0, 10)]), 100.0)

  def test_area_of_an_l_shape(self):
    poly = [(0, 0), (10, 0), (10, 4), (4, 4), (4, 10), (0, 10)]
    self.assertAlmostEqual(footprint.area(poly), 64.0)

  def test_area_is_orientation_independent(self):
    cw = [(0, 0), (0, 10), (10, 10), (10, 0)]
    self.assertAlmostEqual(footprint.area(cw), 100.0)

  def test_area_of_a_degenerate_ring_is_zero(self):
    self.assertEqual(footprint.area([(0, 0), (1, 1)]), 0.0)

  def test_bbox_and_aspect(self):
    w, h = footprint.bbox([(0, 0), (80, 0), (80, 40), (0, 40)])
    self.assertEqual((w, h), (80, 40))
    self.assertAlmostEqual(footprint.aspect([(0, 0), (80, 0), (80, 40),
                                             (0, 40)]), 2.0)

  def test_aspect_of_a_zero_width_ring_is_not_a_division_error(self):
    self.assertEqual(footprint.aspect([(0, 0), (0, 0), (0, 0)]), 0.0)

  def test_storey_count_reads_the_aggregation(self):
    st = stepread.statements(
        HEAD
        + "#70=IFCBUILDING('g7',$,'S',$,$,$,$,$);\n"
        + "#71=IFCBUILDINGSTOREY('y0',$,'S1',$,$,$,$,$,$,0.);\n"
        + "#72=IFCBUILDINGSTOREY('y1',$,'S2',$,$,$,$,$,$,4.5);\n"
        + "#73=IFCRELAGGREGATES('r7',$,$,$,#70,(#71,#72));\n"
        + TAIL)
    n = footprint.storey_count(st)
    self.assertEqual(n.get("S"), 2)
    self.assertEqual(n.get("A"), 0 if "A" in n else None)

  def test_storeys_are_not_counted_through_the_site(self):
    st = stepread.statements(
        HEAD
        + "#70=IFCBUILDING('g7',$,'S',$,$,$,$,$);\n"
        + "#71=IFCBUILDINGSTOREY('y0',$,'S1',$,$,$,$,$,$,0.);\n"
        + "#72=IFCSITE('s7',$,'SITE',$,$,$,$,$,$,$,$,$,$,$);\n"
        + "#73=IFCRELAGGREGATES('r7',$,$,$,#72,(#70,#71));\n"
        + TAIL)
    self.assertEqual(footprint.storey_count(st), {})


if __name__ == "__main__":
  unittest.main()
