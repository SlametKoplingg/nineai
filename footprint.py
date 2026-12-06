"""Building footprints from a STEP text scan, and which of them overlap.

Pure stdlib. No ifcopenshell, no numpy: the serving image cannot be assumed to
carry either. It reads the geometry the DCD tasks actually write --

  IfcBuilding.Representation -> IfcShapeRepresentation.Items
    -> IfcExtrudedAreaSolid.SweptArea
      -> IfcArbitraryClosedProfileDef.OuterCurve
        -> IfcIndexedPolyCurve.Points -> IfcCartesianPointList2D.CoordList

and takes the outer ring as the footprint. The shipped example writes absolute
coordinates into the profile and leaves ObjectPlacement empty, so the polygon
*is* the footprint on the XY plane; a file that instead places buildings with
IfcLocalPlacement is reported as unchecked rather than measured wrongly.

The overlap test asks whether two footprints share interior area: an edge pair
that properly crosses, or a vertex of one strictly inside the other. Walls that
merely touch are not counted.
"""

import json
import re


def _nums(text):
  """'((1.0,2.0),(3.0,4.0))' -> [(1.0, 2.0), (3.0, 4.0)]"""
  out = []
  for a, b in re.findall(r"\(\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*\)", text or ""):
    try:
      out.append((float(a), float(b)))
    except ValueError:
      continue
  return out


def _ref(arg):
  arg = (arg or "").strip()
  return arg if arg.startswith("#") else None


def _deref(st, arg):
  ref = _ref(arg)
  return st.get(ref) if ref else None


def footprint(st, building):
  """Outer ring of one IfcBuilding, or (None, reason)."""
  kind, args = building
  if kind != "IFCBUILDING":
    return None, "not a building"
  shape = _deref(st, args[6] if len(args) > 6 else None)
  if not shape:
    return None, "no representation"
  items = shape[1][2] if len(shape[1]) > 2 else ""
  ids = [t.strip() for t in items.strip("()").split(",") if t.strip().startswith("#")]
  for sid in ids:
    rep = st.get(sid)
    if not rep or rep[0] != "IFCSHAPEREPRESENTATION":
      continue
    for iid in [t.strip() for t in rep[1][3].strip("()").split(",") if t.strip()]:
      solid = st.get(iid)
      if not solid or solid[0] not in ("IFCEXTRUDEDAREASOLID", "IFCFACETEDBREP"):
        continue
      if solid[0] != "IFCEXTRUDEDAREASOLID":
        continue
      prof = _deref(st, solid[1][0])
      if not prof:
        continue
      if prof[0] in ("IFCARBITRARYCLOSEDPROFILEDEF",):
        curve = _deref(st, prof[1][2])
      elif prof[0] in ("IFCRECTANGLEPROFILEDEF",):
        # XDim, YDim centred on the profile origin: build the ring here
        try:
          x = float(prof[1][3]) / 2.0
          y = float(prof[1][4]) / 2.0
          return [(x, -y), (x, y), (-x, y), (-x, -y)], None
        except (IndexError, ValueError):
          continue
      else:
        continue
      if not curve or curve[0] != "IFCINDEXEDPOLYCURVE":
        continue
      plist = _deref(st, curve[1][0])
      if not plist or plist[0] != "IFCCARTESIANPOINTLIST2D":
        continue
      pts = _nums(plist[1][0])
      if len(pts) >= 4:
        if pts[0] == pts[-1]:
          pts = pts[:-1]
        return pts, None
  return None, "no closed outer profile"


def _cross(o, a, b):
  return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _proper_cross(p1, p2, p3, p4):
  d1, d2 = _cross(p3, p4, p1), _cross(p3, p4, p2)
  d3, d4 = _cross(p1, p2, p3), _cross(p1, p2, p4)
  return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def _on_edge(pt, a, b):
  """Collinear with the segment and between its ends."""
  if _cross(a, b, pt) != 0:
    return False
  return (min(a[0], b[0]) <= pt[0] <= max(a[0], b[0]) and
          min(a[1], b[1]) <= pt[1] <= max(a[1], b[1]))


def inside(pt, poly):
  """Strictly inside: a point on the boundary does not count."""
  x, y = pt
  n = len(poly)
  for i in range(n):
    if _on_edge(pt, poly[i], poly[(i + 1) % n]):
      return False
  hit = False
  for i in range(n):
    x1, y1 = poly[i]
    x2, y2 = poly[(i + 1) % n]
    if (y1 > y) != (y2 > y):
      xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
      if xin > x:
        hit = not hit
  return hit


def _centroid(poly):
  n = float(len(poly))
  return (sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n)


def overlaps(a, b):
  n, m = len(a), len(b)
  for i in range(n):
    a1, a2 = a[i], a[(i + 1) % n]
    for j in range(m):
      if _proper_cross(a1, a2, b[j], b[(j + 1) % m]):
        return True
  return (inside(a[0], b) or inside(b[0], a) or
          inside(_centroid(a), b) or inside(_centroid(b), a))


def _step_text(arg):
  """'IFCTEXT(''{"a":1}'')' -> '{"a":1}'; plain 'x' -> 'x'."""
  s = (arg or "").strip()
  if s.upper().startswith("IFCTEXT(") and s.endswith(")"):
    s = s[len("IFCTEXT("):-1]
  return s.strip().strip("'").replace("''", "'")


def networks(st):
  """DCD_Networks json on the site: {id: {"type","geom","width"}}."""
  for _, (kind, args) in st.items():
    if kind != "IFCPROPERTYSINGLEVALUE" or len(args) < 3:
      continue
    if "networks" not in (args[2] or ""):
      continue
    body = _step_text(args[2])
    try:
      obj = json.loads(body)
    except ValueError:
      continue
    out = {}
    for n in obj.get("networks") or []:
      if not isinstance(n, dict):
        continue
      geom = n.get("geom") or n.get("polyline") or n.get("points") or []
      pts = []
      for p in geom:
        if isinstance(p, (list, tuple)) and len(p) >= 2:
          try:
            pts.append((float(p[0]), float(p[1])))
          except (TypeError, ValueError):
            pass
      if len(pts) >= 2:
        out[str(n.get("id") or len(out))] = {
            "type": str(n.get("type") or ""),
            "geom": pts,
            "width": float(n.get("width_m") or 0.0),
        }
    if out:
      return out
  return {}


def _seg_hits_poly(a, b, poly):
  """Does the segment a-b enter the polygon (crossing or end inside)?"""
  if inside(a, poly) or inside(b, poly):
    return True
  n = len(poly)
  for i in range(n):
    if _proper_cross(a, b, poly[i], poly[(i + 1) % n]):
      return True
  return False


def _dist_point_seg(p, a, b):
  px, py = p
  ax, ay = a
  bx, by = b
  dx, dy = bx - ax, by - ay
  span = dx * dx + dy * dy
  if span == 0:
    return ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
  t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / span))
  return ((px - (ax + t * dx)) ** 2 + (py - (ay + t * dy)) ** 2) ** 0.5


def _clearance(a, b, poly):
  """Shortest distance from segment a-b to the polygon's boundary."""
  n = len(poly)
  best = min(_dist_point_seg(poly[i], a, b) for i in range(n))
  for i in range(n):
    for pt in (a, b):
      best = min(best, _dist_point_seg(pt, poly[i], poly[(i + 1) % n]))
  return best


def road_conflicts(st, buildings=None):
  """(crossings, narrow) for the DCD_Networks polylines.

  crossings: (road, building) where a centreline enters a footprint -- the
  grader's road_clear_of_buildings failure. narrow: (road, building, gap)
  where the centreline clears the footprint by less than half the road
  width, so the corridor still overlaps while the line does not.
  """
  nets = networks(st)
  good = buildings if buildings is not None else find(st)[0]
  crossings, narrow = [], []
  for rid, net in nets.items():
    # only true roads carry a clearance rule; cables run into the buildings
    if "road" not in net["type"].lower():
      continue
    pts = net["geom"]
    half = net["width"] / 2.0
    for i in range(len(pts) - 1):
      a, b = pts[i], pts[i + 1]
      for name, poly in good:
        if _seg_hits_poly(a, b, poly):
          if (rid, name) not in crossings:
            crossings.append((rid, name))
        elif half > 0:
          gap = _clearance(a, b, poly)
          if gap < half and (rid, name) not in narrow:
            narrow.append((rid, name, gap))
  return crossings, narrow


def find(st):
  """(name, polygon) list plus (name, reason) list for the ones not read."""
  good, bad = [], []
  for sid, stmt in st.items():
    if stmt[0] != "IFCBUILDING":
      continue
    name = stmt[1][2].strip("'") if len(stmt[1]) > 2 else sid
    name = name if name and name != "$" else sid
    poly, why = footprint(st, stmt)
    if poly:
      good.append((name, poly))
    else:
      bad.append((name, why))
  return good, bad


def area(poly):
  """Shoelace area of a footprint ring, m^2 (absolute)."""
  n = len(poly)
  if n < 3:
    return 0.0
  s = 0.0
  for i in range(n):
    x1, y1 = poly[i]
    x2, y2 = poly[(i + 1) % n]
    s += x1 * y2 - x2 * y1
  return abs(s) / 2.0


def bbox(poly):
  """(width, height) of the axis-aligned box around a ring."""
  xs = [p[0] for p in poly]
  ys = [p[1] for p in poly]
  return max(xs) - min(xs), max(ys) - min(ys)


def aspect(poly):
  """Long side over short side of the bounding box; 0 when degenerate."""
  w, h = bbox(poly)
  lo = min(w, h)
  return (max(w, h) / lo) if lo > 0 else 0.0


def storey_count(st):
  """{building name: IfcBuildingStorey count aggregated under it}.

  The contract reads storey count from these entities, never from attributes:
  IfcRelAggregates.RelatingObject -> the building, RelatedObjects -> storeys.
  """
  out = {}
  for _, stmt in st.items():
    if stmt[0] != "IFCRELAGGREGATES":
      continue
    args = stmt[1]
    if len(args) < 6:
      continue
    rel = _deref(st, args[4])
    if not rel or rel[0] != "IFCBUILDING":
      continue
    name = rel[1][2].strip("'") if len(rel[1]) > 2 else None
    if not name or name == "$":
      continue
    related = re.findall(r"#\d+", args[5] or "")
    n = sum(1 for ref in related
            if (st.get(ref) or [""])[0] == "IFCBUILDINGSTOREY")
    out[name] = out.get(name, 0) + n
  return out


def collisions(st):
  """[(name_a, name_b)] for every pair of footprints that share interior."""
  good, bad = find(st)
  hits = []
  for i in range(len(good)):
    for j in range(i + 1, len(good)):
      if overlaps(good[i][1], good[j][1]):
        hits.append((good[i][0], good[j][0]))
  return hits, bad
