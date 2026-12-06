"""Checks an IFC deliverable against the contract the task itself ships.

The IFC tasks in the dev set state their file-level and model-structure
rules in a document the agent can read (`docs/ifc_contract.md`). The model
reads that document and still hands in files that fail on a single
mechanical rule — dev24/dev25 wrote 1,098 and 10,606 bytes of IFC and both
graded 0.0, the second on `units:no_length_unit` alone. The rules were
written down; nothing made the agent test them.

This module turns those written rules into a check the agent can run on
its own file. Nothing here is learned from a grader: every finding names a
rule that the contract document spells out in one line, and the check only
uses the public IFC schema through ifcopenshell.
"""

import os
import re
import tempfile

import stepread

try:  # the ship image may not carry ifcopenshell; the text scan still works
  import ifcopenshell
  import ifcopenshell.geom
except ImportError:  # pragma: no cover - exercised by the serve interpreter
  ifcopenshell = None

# Building names the contract's per-building gates use, kept in one place so
# the report can quote the failure the grader would report.
PASS, FAIL, WARN = "PASS", "FAIL", "WARN"


def _open(data):
  """Opens IFC bytes through a temporary file, or returns an error line."""
  fd, path = tempfile.mkstemp(suffix=".ifc")
  try:
    with os.fdopen(fd, "wb") as out:
      out.write(data)
    return ifcopenshell.open(path), None
  except Exception as exc:  # noqa: BLE001 - any parse failure is a finding
    return None, f"{type(exc).__name__}: {exc}"[:300]
  finally:
    try:
      os.unlink(path)
    except OSError:
      pass


def _units(model):
  """(verdict, text) for the project's length unit."""
  projects = model.by_type("IfcProject")
  if not projects:
    return FAIL, "file:project_count - no IfcProject"
  seen, kinds = [], []
  for project in projects:
    assign = project.UnitsInContext
    for unit in getattr(assign, "Units", None) or []:
      kind = unit.UnitType or "?"
      if kind == "LENGTHUNIT":
        if unit.is_a("IfcSIUnit"):
          seen.append(f"SI {unit.Prefix or 'none'} {unit.Name}")
        else:
          seen.append(type(unit).__name__)
      kinds.append(kind)
  if not seen:
    return FAIL, (
        "units:no_length_unit - no LENGTHUNIT in the project's"
        " IfcUnitAssignment; the contract wants"
        " IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)"
    )
  exact = [s for s in seen if s == "SI none METRE"]
  if not exact:
    return FAIL, (
        f"units:not_metre - length unit is {seen[0]!r}; the contract wants"
        " SI METRE with no prefix (IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.))"
    )
  return PASS, f"length unit {exact[0]}"


def _structure(model):
  """Findings for site/building/storey aggregation."""
  out = []
  sites, buildings = model.by_type("IfcSite"), model.by_type("IfcBuilding")
  storeys = model.by_type("IfcBuildingStorey")
  out.append(
      (PASS if sites else FAIL,
       f"sites: {len(sites)}" if sites else
       "no IfcSite - the contract wants one IfcSite aggregated under the"
       " project")
  )
  out.append(
      (PASS if buildings else FAIL,
       f"buildings: {len(buildings)}" if buildings else
       "file:no_buildings - nothing to extract")
  )
  children = {}
  for rel in model.by_type("IfcRelAggregates"):
    parent = rel.RelatingObject
    if parent is None:
      continue
    children.setdefault(parent.id(), []).extend(
        c for c in rel.RelatedObjects if c is not None)
  for building in buildings:
    kids = children.get(building.id(), [])
    own = [k for k in kids if k.is_a("IfcBuildingStorey")]
    if own:
      lifts = ", ".join(
          f"{k.Elevation:g}" if isinstance(k.Elevation, float)
          else str(k.Elevation) for k in own)
      out.append((PASS, f"{building.Name or building.id()}: {len(own)}"
                        f" storey(ies) at z = {lifts}"))
    else:
      out.append((WARN, f"{building.Name or building.id()}: no storeys"
                        f" aggregated - the contract requires one"
                        f" IfcBuildingStorey per storey for uses with a"
                        f" required gross floor area"))
  return out


def _psets(model):
  """DCD_Layout / DCD_Networks presence and keys."""
  by_object = {}
  for rel in model.by_type("IfcRelDefinesByProperties"):
    pset = rel.RelatingPropertyDefinition
    if pset is None or not pset.is_a("IfcPropertySet"):
      continue
    keys = [getattr(p, "Name", "?") for p in (pset.HasProperties or [])]
    for obj in rel.RelatedObjects or []:
      if obj is not None:
        by_object.setdefault(obj.id(), {})[pset.Name] = keys
  out = []
  for building in model.by_type("IfcBuilding"):
    keys = by_object.get(building.id(), {}).get("DCD_Layout")
    name = building.Name or building.id()
    if keys is None:
      out.append((FAIL, f"{name}: no DCD_Layout property set - the contract"
                        f" wants LayoutId, LayoutType, Phase (and"
                        f" GrossFloorAreaM2 for storeyed uses)"))
      continue
    missing = [k for k in ("LayoutId", "LayoutType", "Phase")
               if k not in keys]
    if missing:
      out.append((FAIL, f"{name}: DCD_Layout is missing {missing}"))
    else:
      out.append((PASS, f"{name}: DCD_Layout has {', '.join(keys)}"))
  for site in model.by_type("IfcSite"):
    keys = by_object.get(site.id(), {}).get("DCD_Networks")
    if keys is None or "json" not in keys:
      out.append((FAIL, "site: no DCD_Networks.json - roads, MV routing and"
                        " the graph are graded from that one JSON string"))
    else:
      out.append((PASS, "site: DCD_Networks.json present"))
  return out


def _solids(model):
  """Per building: a Body representation it can tessellate, and its height."""
  settings = ifcopenshell.geom.settings()
  out = []
  for building in model.by_type("IfcBuilding"):
    name = building.Name or str(building.id())
    rep = getattr(building, "Representation", None)
    bodies = [r for r in (getattr(rep, "Representations", None) or [])
              if (r.RepresentationIdentifier or "").lower() == "body"]
    if not bodies:
      out.append((FAIL, f"{name}:no_body - no Body representation"))
      continue
    try:
      shape = ifcopenshell.geom.create_shape(settings, building)
      verts = shape.geometry.verts
      if not verts:
        out.append((FAIL, f"{name}:zero_volume - nothing to tessellate"))
        continue
      zs, xs, ys = verts[2::3], verts[0::3], verts[1::3]
      out.append((PASS, f"{name}: Body tessellates, max z ="
                        f" {max(zs):.2f} m, extent x {max(xs) - min(xs):.1f}"
                        f" m, y {max(ys) - min(ys):.1f} m"))
    except Exception as exc:  # noqa: BLE001 - an unreadable solid is the point
      out.append((FAIL, f"{name}:no_body - tessellation failed"
                        f" ({type(exc).__name__}: {exc})"[:220]))
  return out


def _text_report(name, data):
  """The same rules read off the STEP text when ifcopenshell is absent.

  It resolves the project's own IfcUnitAssignment, walks the aggregation to
  count buildings and storeys, and follows IfcRelDefinesByProperties to the
  property-set names - the rules these IFC gates actually turn on. Geometry
  is out of scope, and the report says so.
  """
  text = data.decode("utf-8", "replace")
  out = []
  if "ISO-10303-21" not in text or "DATA;" not in text:
    return (f"FAIL file:parse_error - {name} does not look like a STEP file"
            f" (no ISO-10303-21 header or DATA section); {len(data)} bytes")
  schema = re.search(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']+)'", text)
  schema = schema.group(1) if schema else "?"
  out.append((PASS, "parses as IFC4 (text scan: entity counts and footprint"
                    " overlap, not full geometry)") if schema == "IFC4" else
             (FAIL, f"file:schema - schema is {schema}, the contract wants"
                    " IFC4"))
  stmts = stepread.statements(text)
  kind = {}
  for sid, (k, a) in stmts.items():
    kind.setdefault(k, []).append(sid)

  def stmt(sid):
    return stmts.get(sid, ["?", []])

  # the project's own unit assignment, not any stray IfcSIUnit in the file
  projects = kind.get("IFCPROJECT", [])
  if len(projects) != 1:
    out.append((FAIL, f"project count is {len(projects)}, the contract wants"
                      " exactly one IfcProject"))
  units = []
  if projects:
    args = stmt(projects[0])[1]
    for aid in stepread.refs(args[8] if len(args) > 8 else ""):
      assignment = stmt(f"#{aid}")
      if assignment[0] != "IFCUNITASSIGNMENT":
        continue
      for uid in stepread.refs(assignment[1][0] if assignment[1] else ""):
        units.append(stmt(f"#{uid}"))
  lengths = [u for u in units if u[0] == "IFCSIUNIT"
             and len(u[1]) > 1 and u[1][1] == ".LENGTHUNIT."]
  if not lengths:
    out.append((FAIL, "units:no_length_unit - the project's"
                      " IfcUnitAssignment carries no LENGTHUNIT; the contract"
                      " wants IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)"))
  else:
    a = lengths[0][1]
    prefix = a[2] if len(a) > 2 else "$"
    unit = a[3] if len(a) > 3 else "$"
    if unit != ".METRE." or prefix != "$":
      out.append((FAIL, f"units:not_metre - length unit is"
                        f" IFCSIUNIT({','.join(a)}); the contract wants SI"
                        " METRE with no prefix"))
    else:
      out.append((PASS, "length unit SI none METRE (project assignment)"))

  sites, builds = kind.get("IFCSITE", []), kind.get("IFCBUILDING", [])
  storeys = kind.get("IFCBUILDINGSTOREY", [])
  out.append((PASS if sites else FAIL,
              f"sites: {len(sites)}" if sites else
              "no IfcSite - the contract wants one IfcSite aggregated under"
              " the project"))
  out.append((PASS if builds else FAIL,
              f"buildings: {len(builds)}" if builds else
              "file:no_buildings - nothing to extract"))
  if builds and storeys:
    out.append((PASS, f"storeys: {len(storeys)} IfcBuildingStorey under"
                      f" {len(builds)} buildings"))
  elif builds:
    out.append((WARN, "no IfcBuildingStorey - the contract requires one per"
                      " storey where gross floor area is required"))

  # property sets, reached the way a checker reaches them
  names = {}
  storey_ids = set(storeys)
  for sid in kind.get("IFCRELAGGREGATES", []):
    a = stmt(sid)[1]
    if len(a) > 4 and a[4].strip().startswith("#") and a[4].strip("# ") in {
        i.lstrip("#") for i in storey_ids}:
      names.setdefault(stepread.string(a[2]), set()).add("storeys")
  for sid in kind.get("IFCRELDEFINESBYPROPERTIES", []):
    a = stmt(sid)[1]
    pset = stmt(f"#{stepread.refs(a[5])[0]}") if len(a) > 5 and stepread.refs(
        a[5]) else ["?", []]
    pname = stepread.string(pset[1][2]) if len(pset[1]) > 2 else ""
    if pname:
      names.setdefault(pname, set())
      names[pname].update(a[4].strip() if len(a) > 4 else "")
  if "DCD_Layout" in names:
    out.append((PASS, "DCD_Layout property set present"))
  else:
    out.append((FAIL, "no DCD_Layout property set - the contract wants"
                      " LayoutId, LayoutType, Phase on each building"))
  if "DCD_Networks" in names:
    out.append((PASS, "site: DCD_Networks present"))
  else:
    out.append((FAIL, "site: no DCD_Networks.json - roads, MV routing and"
                      " the graph are graded from that one JSON string"))
  # footprints, from the same text the file already parsed
  out.extend(_geom_findings(stmts, len(kind.get("IFCBUILDING", [])),
                            _task_view(name)))
  return render(out)


def _task_view(name):
  """The task's own agent_view.json, found beside the submitted file.

  Every IFC task in this set ships the program the model has to satisfy in
  `agent_view.json` at the task root, next to `submission/`. Reading it is the
  same act as reading `docs/ifc_contract.md`: it is an input the task hands
  the agent, not anything the grader keeps back. Returns None when the file
  is not there, and the program checks are then simply not run.
  """
  try:
    import json
    d = os.path.dirname(os.path.abspath(name))
    for _ in range(4):
      p = os.path.join(d, "agent_view.json")
      if os.path.isfile(p):
        with open(p, encoding="utf-8") as fh:
          return json.load(fh)
      d = os.path.dirname(d)
  except Exception:  # noqa: BLE001 - a missing program is not a file error
    return None
  return None


def _program_findings(stmts, view):
  """Measured area / aspect / GFA against the program's own numbers.

  The program block in agent_view.json gives, per building id, `min_area_m2`,
  optional `aspect_max` and optional `min_gfa_m2`. The contract then defines
  GFA as measured footprint area x storey count, with storeys read from
  IfcBuildingStorey entities aggregated under the building. Every number below
  is measured from the file; nothing is assumed or graded.
  """
  import footprint
  items = (view or {}).get("program") or []
  if not items:
    return []
  out = []
  good, _bad = footprint.find(stmts)
  polys = {n: p for n, p in good}
  storeys = footprint.storey_count(stmts)
  ok_area, ok_gfa = 0, 0

  def _pick(bid, count):
    if bid in polys:
      return [(bid, polys[bid])]
    if count and count > 1:  # DH_P2 -> DH_P2_A, DH_P2_B, ...
      pref = [n for n in polys if n == bid or n.startswith(bid + "_")]
      return [(n, polys[n]) for n in sorted(pref)]
    return []

  named = [i for i in items if i.get("id")]
  if named and not any(_pick(i.get("id"), i.get("count")) for i in named):
    # a reference file or a model that renamed every building: one warning
    # beats seven "missing" failures that point at the wrong problem
    return [(WARN, "program not applied: none of the program ids ("
                   + ", ".join(str(i.get("id")) for i in named)
                   + ") name a building in this file")]

  for item in items:
    bid = item.get("id")
    if not bid:
      continue
    want = item.get("min_area_m2")
    count = item.get("count")
    got = _pick(bid, count)
    if not got:
      out.append((FAIL, f"program:missing - the program asks for {bid}, no"
                        " building of that name has a readable footprint"))
      continue
    got_area = sum(footprint.area(p) for _, p in got)
    if count and count > 1 and len(got) < count:
      out.append((WARN, f"program:count - {bid} appears {len(got)} time(s),"
                        f" the program asks for {count}"))
    if want:
      if got_area + 1e-6 < want:
        out.append((FAIL, f"area:min - {bid} footprint {got_area:.1f} m2, the"
                          f" program wants at least {want} m2 (short by"
                          f" {want - got_area:.1f})"))
      else:
        ok_area += 1
    amax = item.get("aspect_max")
    if amax:
      a = max(footprint.aspect(p) for _, p in got)
      if a > amax + 1e-9:
        out.append((FAIL, f"aspect:max - {bid} footprint is {a:.2f}:1, the"
                          f" program allows at most {amax}:1"))
    gmin = item.get("min_gfa_m2")
    if gmin:
      n = max((storeys.get(bid, 0) for b, _ in got), default=0)
      gfa = got_area * n
      if n == 0:
        out.append((FAIL, f"gfa:min - {bid} has no IfcBuildingStorey"
                          " aggregated under it, so its GFA reads 0 m2;"
                          f" the program wants {gmin} m2"))
      elif gfa + 1e-6 < gmin:
        out.append((FAIL, f"gfa:min - {bid} GFA {gfa:.1f} m2 ({got_area:.1f}"
                          f" x {n} storeys), the program wants at least"
                          f" {gmin} m2"))
      else:
        ok_gfa += 1
  checked = [i.get("id") for i in items if i.get("min_area_m2")]
  if ok_area == len(checked):
    out.append((PASS, f"area:min - all {ok_area} program buildings meet their"
                      " minimum footprint area"))
  gchecked = [i.get("id") for i in items if i.get("min_gfa_m2")]
  if gchecked and ok_gfa == len(gchecked):
    out.append((PASS, f"gfa:min - all {ok_gfa} storeyed buildings meet their"
                      " minimum gross floor area"))
  out.append((WARN, "DCD_Layout GrossFloorAreaM2 values are not cross-checked"
                    " against the measured GFA; keep them equal."))
  return out


def _geom_findings(stmts, n_buildings=None, view=None):
  """Footprint overlap and road clearance, read off the STEP text.

  Runs in both modes: ifcopenshell tessellates solids but does not answer
  these two questions, and these are the ones that zero a submission.
  """
  out = []
  try:
    import footprint
    hits, unread = footprint.collisions(stmts)
    for a, b in hits:
      out.append((FAIL, f"geometry:no_overlap - {a} overlaps {b}"
                        " (footprints share interior area)"))
    if not hits:
      n = n_buildings if n_buildings is not None else len(
          footprint.find(stmts)[0])
      out.append((PASS, f"geometry:no_overlap - none of the {n} building"
                        " footprints overlap"))
    for name, why in unread:
      out.append((WARN, f"geometry:{name} footprint not read ({why})"))
    cross, narrow = footprint.road_conflicts(stmts)
    for rid, bname in cross:
      out.append((FAIL, f"road_clear_of_buildings - road {rid} crosses"
                        f" {bname} (centreline enters the footprint)"))
    for rid, bname, gap in narrow:
      out.append((WARN, f"road {rid} clears {bname} by only {gap:.1f} m,"
                        " less than half its width"))
    if not cross and not narrow and footprint.networks(stmts):
      out.append((PASS, "roads:no building crossed by the DCD_Networks"
                        " centreline"))
    out.append((WARN, "geometry not fully checked: heights, storey volumes"
                      " and solid-level clashes are unverified (footprint and"
                      " road overlap are)"))
  except Exception as exc:  # never let a geometry parse kill the whole check
    out.append((WARN, f"geometry check skipped: {type(exc).__name__}: {exc}"))
  if view:
    try:
      out.extend(_program_findings(stmts, view))
    except Exception as exc:  # a broken program block is not a file failure
      out.append((WARN, f"program check skipped: {type(exc).__name__}: {exc}"))
  return out


def render(findings):
  """The findings as the tool result the model reads."""
  lines = [f"[{v}] {t}" for v, t in findings]
  fails = sum(1 for v, _ in findings if v == FAIL)
  warns = sum(1 for v, _ in findings if v == WARN)
  lines.append(f"--- {fails} FAIL, {warns} WARN")
  return "\n".join(lines)


def check(name, data):
  """Checks IFC bytes against the contract and returns the report text."""
  if ifcopenshell is None:
    return _text_report(name, data)
  model, error = _open(data)
  if model is None:
    return (f"FAIL file:parse_error - {name} does not open as IFC"
            f" ({error})")
  findings = [(PASS, f"parses as {model.schema}")]
  if model.schema != "IFC4":
    findings.append((FAIL, f"file:schema - schema is {model.schema}, the"
                           f" contract wants IFC4"))
  try:
    findings.append(_units(model))
  except Exception as exc:  # noqa: BLE001 - a broken unit graph is a finding
    findings.append((FAIL, f"units:invalid - {type(exc).__name__}: {exc}"[:220]))
  for step in (_structure, _psets, _solids):
    try:
      findings.extend(step(model))
    except Exception as exc:  # noqa: BLE001 - keep the rest of the report
      findings.append((FAIL, f"{step.__name__}: {type(exc).__name__}:"
                             f" {exc}"[:220]))
  try:
    import stepread
    stmts = stepread.statements(data.decode("utf-8", "replace"))
    findings.extend(_geom_findings(stmts, len(model.by_type("IfcBuilding")),
                                   _task_view(name)))
  except Exception as exc:  # noqa: BLE001 - geometry stays a soft finding
    findings.append((WARN, f"geometry check skipped: {type(exc).__name__}:"
                           f" {exc}"))
  return render(findings)
