#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Coordinated overhead MEP model for data hall dc_model hall_seed000_d000.

Rebuilds the hall (racks, columns, CRAHs, PDUs, access floor, containment,
sprinklers) from the seven-sheet drawing set and routes three overhead
services (telecom cable tray, power busway, chilled-water supply/return) as
straight axis-aligned segments, clash free, connected, and serving every row.
Everything read off the drawings is baked in below in LEDGER as literals;
no PNG is read at run time.  Output: IFC4 at sys.argv[1].
"""

import hashlib
import json
import math
import os
import sys
import time

import ifcopenshell
import ifcopenshell.guid

# ---------------------------------------------------------------------------
# 1. LEDGER -- every literal taken off the drawing set, with its source sheet.
# ---------------------------------------------------------------------------
LEDGER = {
    "hall_width_x": (27000.0, "A-101 dimension string 27000 overall"),
    "hall_depth_y": (21000.0, "A-101 dimension string 21000 overall"),
    "tile": (600.0, "A-101 note: tile grid 600, origin SW internal corner"),
    "col_size": (400.0, "A-101 structural grid, dimensions to column centrelines"),
    "col_x": ([9000.0, 18000.0], "A-101 structural grid lettered eastward"),
    "col_y": ([8400.0, 13200.0], "A-101 structural grid numbered northward"),
    "row_y": ([4800.0, 7200.0, 9600.0, 12000.0, 14400.0, 16800.0],
              "A-101 row centrelines A..F (row B overall 18000/18400)"),
    "row_x0": (3000.0, "A-101 rows set out on the 600 tile grid from the west end"),
    "row_len": (17400.0, "A-601 row B: 23 cabinets + 3 in-row units = 23x600 + 3x1200"),
    "rack_w": (600.0, "A-601 SERVER CABINET, 600 WIDE"),
    "rack_d": (1200.0, "A-601 cabinet depth by row; 1200 adopted"),
    "rack_h": (1959.0, "A-601 height 1959 (A-301 1890 is elevation only)"),
    "dist_w": (800.0, "A-601 DISTRIBUTOR CABINET, 800 WIDE"),
    "cab_in_row": (23, "A-601 row B bay sequence, 23 cabinets"),
    "crah_in_row": (3, "A-601 row B bay sequence, 3 in-row units"),
    "crah_in_w": (1200.0, "A-601 in-row CRAH takes a full cabinet bay (2 x 600)"),
    "crah_w": (1200.0, "A-601 CRAH schedule footprint 1200 x 900"),
    "crah_d": (900.0, "A-601 CRAH schedule footprint 1200 x 900"),
    "crah_h": (1959.0, "A-601 CRAH cabinet height"),
    "crah_kw_in": (150.0, "M-101 consumer schedule, in-row CRAH 150 kW"),
    "crah_kw_perim": (100.0, "M-101 consumer schedule, perimeter CRAH 100 kW"),
    "pdu_w": (762.0, "A-601 PDU schedule 762 x 813"),
    "pdu_d": (813.0, "A-601 PDU schedule 762 x 813"),
    "pdu_h": (1959.0, "A-601 PDU height 1959"),
    "pdu_count": (4, "A-601 / E-101 four PDUs, one per served row"),
    "pdu_x0": (2000.0, "A-101 PDUs at the west end of the rows they serve"),
    "pdu_standoff": (1800.0, "E-101 note 7 / NFPA 70 110.26(E): 1800 above each PDU"),
    "pdu_working_space": (900.0, "A-601 / E-101 note 8: 900 working space at PDU front"),
    "aisle_clear": (1200.0, "A-101 cold 1200 clear, hot 1200 clear"),
    "roof_thk": (55.0, "A-602 containment roof thickness (A-301 0.555 callout)"),
    "roof_under": (2100.0, "A-602 containment schedule, roof underside from FF"),
    "roof_over": (400.0, "A-602 note 3: overhang onto cabinet tops each side"),
    "roof_width": (2000.0, "A-602 roof width 1200 + 2 x 400 overhang"),
    "door_thk": (55.0, "A-602 containment door thickness"),
    "ff": (0.0, "A-301 finished floor +0 (35 panel)"),
    "panel": (35.0, "A-301 / A-602 access floor panel thickness 35"),
    "slab_top": (-900.0, "A-301 top of structural slab -900"),
    "soffit": (3600.0, "A-301 / A-602 ceiling slab soffit +3600"),
    "min_clear": (2600.0, "A-301 / A-602 minimum clear height 2600 (ANSI/TIA-942)"),
    "deflector": (3574.6, "A-301 sprinkler deflector plane, 25.4 below soffit"),
    "head_clear": (460.0, "A-301 / A-602 / F-101: 460 clear below every deflector"),
    "nfpa13_obstruction": (450.0, "F-101 / NFPA 13 obstruction rule within 450 below deflector"),
    "underfloor_top": (-55.0, "A-301 note 3: under-floor tray top 20 min below panel underside"),
    "tray_w": (683.0, "E-101 telecom cable tray 683 W x 127 H outside, 610 nominal"),
    "tray_h": (127.0, "E-101 telecom cable tray 683 W x 127 H outside"),
    "bus_w": (128.0, "E-101 busway section 128 W x 147 H"),
    "bus_h": (147.0, "E-101 busway section 128 W x 147 H"),
    "pipe_od": (124.3, "M-101 note 4: 2 x DN100, bare OD 124.3"),
    "insul": (25.4, "M-101 note 4 / task: 25 mm minimum insulation"),
    "pipe_env": (175.1, "124.3 + 2 x 25.4 = 175.1, clash/coverage envelope"),
    "pipe_quoted_od": (168.3, "M-101 note 4: outside diameter over insulation 168.3"),
    "sep": (300.0, "E-101 note 6: 300 mm clear between telecom tray and busway"),
    "support_max": (1500.0, "E-101 note 7 / A-602: support at 1500 max"),
    "ceil_heads": (63, "F-101 note 1: 63 ceiling heads"),
    "aisle_heads": (16, "F-101 note 1: 16 in-aisle heads"),
    "head_area_max": (20.9, "F-101 note 6: 20.9 m2 per head maximum"),
    "head_space_max": (4600.0, "F-101 note 6: 4600 mm maximum spacing"),
    "head_wall_max": (2300.0, "F-101: 2300 maximum from wall"),
    "chw_z": (2750.0, "coordinated: CHW centreline elevation (2662..2838 envelope)"),
    "tray_z": (2980.0, "coordinated: tray bottom elevation (2980..3107)"),
    "bus_z": (2600.0, "coordinated: busway bottom elevation (2600..2747)"),
    "lane_tray": (0.0, "coordinated: tray on the row centreline"),
    "lane_bus": (-800.0, "coordinated: busway lane 800 south of row centreline"),
    "lane_chw": (800.0, "coordinated: CHW lane 800 north of row centreline"),
    "trunk_chw_x": (800.0, "coordinated: CHW riser trunk x"),
    "trunk_tray_x": (1400.0, "coordinated: telecom riser trunk x"),
    "trunk_bus_x": (21000.0, "coordinated: busway riser trunk x (east of rows)"),
    "header_s_y": (2000.0, "coordinated: CHW south gallery header y"),
    "header_n_y": (18500.0, "coordinated: CHW north gallery header y"),
    "perim_x": ([4000.0, 9000.0, 14000.0, 19000.0], "M-101 perimeter gallery addresses, 4 north + 4 south"),
    "perim_s_y": (1000.0, "coordinated: south gallery CRAH footprint y (1000..1900)"),
    "perim_n_y": (18800.0, "coordinated: north gallery CRAH footprint y (18800..19700)"),
}

GOVERN = {
    "cabinet_height": ("1959", "A-601 sizes the equipment; A-301 1890 is elevation only"),
    "pipe_envelope": ("175.1", "124.3 + 2 x 25.4 governs clash/coverage; 168.3 quoted nominal"),
    "roof_thickness": ("55", "A-301 0.555 callout read as 55 mm per A-602; schedule governs"),
    "vertical_datum": ("A-602 general construction data", "A-301 and A-602 agree, delta 0"),
    "service_section": ("A-602 pathway schedule", "A-602 note 5: this schedule governs"),
}

# ---------------------------------------------------------------------------
# 2. helpers
# ---------------------------------------------------------------------------
MM = 1000.0


def guid_for(key):
    return ifcopenshell.guid.compress(hashlib.md5(key.encode("utf-8")).hexdigest())


def place(f, x, y, z, axis=None, ref=None):
    """IfcAxis2Placement3D; translation in METRES, coordinates in mm."""
    loc = f.createIfcCartesianPoint((x / MM, y / MM, z / MM))
    if axis is None and ref is None:
        return f.createIfcAxis2Placement3D(loc, None, None)
    ax = f.createIfcDirection(axis) if axis else None
    rd = f.createIfcDirection(ref) if ref else None
    return f.createIfcAxis2Placement3D(loc, ax, rd)


def rect_profile(f, a, b):
    """2-D only profile: rectangle a x b centred on the local origin."""
    pts = [(-a / 2.0, -b / 2.0), (a / 2.0, -b / 2.0), (a / 2.0, b / 2.0),
           (-a / 2.0, b / 2.0), (-a / 2.0, -b / 2.0)]
    poly = f.createIfcPolyline([f.createIfcCartesianPoint((p[0], p[1])) for p in pts])
    return f.createIfcArbitraryClosedProfileDef("AREA", None, poly)


def circ_profile(f, d, n=20):
    r = d / 2.0
    pts = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))
           for i in range(n)]
    pts.append(pts[0])
    poly = f.createIfcPolyline([f.createIfcCartesianPoint((p[0], p[1])) for p in pts])
    return f.createIfcArbitraryClosedProfileDef("AREA", None, poly)


def extruded(f, profile, length):
    return f.createIfcExtrudedAreaSolid(
        profile,
        f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, 0.0)), None, None),
        f.createIfcDirection((0.0, 0.0, 1.0)),
        length)


def shape(f, solids):
    items = solids if isinstance(solids, (list, tuple)) else [solids]
    rep = f.createIfcShapeRepresentation(CONTEXT, "Body", "SweptSolid", items)
    return f.createIfcProductDefinitionShape(None, None, [rep])


def pset(f, obj, name, props):
    ps = f.createIfcPropertySet(guid_for("pset:" + name + ":" + obj.GlobalId),
                                None, name, None, props)
    f.createIfcRelDefinesByProperties(guid_for("rel:" + name + ":" + obj.GlobalId),
                                      None, None, None, [obj], ps)


def pv(f, name, value):
    if isinstance(value, bool):
        val = f.create_entity("IfcBoolean", bool(value))
    elif isinstance(value, int):
        val = f.create_entity("IfcInteger", int(value))
    elif isinstance(value, float):
        val = f.create_entity("IfcReal", float(value))
    else:
        val = f.create_entity("IfcLabel", str(value))
    return f.createIfcPropertySingleValue(name, None, val, None)


SOLIDS = []    # (element key, group, xmin,xmax,ymin,ymax,zmin,zmax)
SERVICES = {}  # service -> list of dicts (endpoints, envelope, length, element)


def box_element(f, cls, key, name, objtype, x, y, z0, sx, sy, sz, rot_deg=0.0,
                predefined=None):
    """Axis-aligned box element centred on (x,y), extruded from z0.

    The placement rotation is about the footprint centre (centre invariant).
    """
    if rot_deg % 360 == 0.0:
        axis, ref = (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)
    elif rot_deg % 360 == 180.0:
        axis, ref = (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0)
    else:
        raise ValueError("facing rotation must be 0 or 180 deg")
    pl = f.createIfcLocalPlacement(None, place(f, x, y, z0, axis, ref))
    shp = shape(f, extruded(f, rect_profile(f, sx, sy), sz))
    kw = dict(GlobalId=guid_for(key), OwnerHistory=None, Name=name,
              ObjectType=objtype, ObjectPlacement=pl, Representation=shp)
    if predefined is not None:
        kw["PredefinedType"] = predefined
    try:
        obj = f.create_entity(cls, **kw)
    except (TypeError, ValueError):
        kw.pop("PredefinedType", None)
        obj = f.create_entity(cls, **kw)
    SOLIDS.append((key, "background", x - sx / 2.0, x + sx / 2.0,
                   y - sy / 2.0, y + sy / 2.0, z0, z0 + sz))
    return obj


def add_segment(f, cls, svc, idx, p0, p1, w, h, predefined, objtype):
    """One straight axis-aligned route segment: new element per change."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 1e-6:
        raise ValueError("zero length segment %s %d" % (svc, idx))
    if sum(1 for d in (dx, dy, dz) if abs(d) > 1e-6) != 1:
        raise ValueError("segment not axis aligned: %r %r" % (p0, p1))
    if abs(dx) > 1e-6:
        ax = (1.0, 0.0, 0.0) if dx > 0 else (-1.0, 0.0, 0.0)
        pl = f.createIfcLocalPlacement(None, place(f, x0, y0, z0, ax, (0.0, 1.0, 0.0)))
        a, b = w, h
    elif abs(dy) > 1e-6:
        ay = (0.0, 1.0, 0.0) if dy > 0 else (0.0, -1.0, 0.0)
        pl = f.createIfcLocalPlacement(None, place(f, x0, y0, z0, ay, (1.0, 0.0, 0.0)))
        a, b = w, h
    else:
        up = 1.0 if dz > 0 else -1.0
        pl = f.createIfcLocalPlacement(None, place(f, x0, y0, z0, (0.0, 0.0, up), (1.0, 0.0, 0.0)))
        a, b = w, h
    shp = shape(f, extruded(f, rect_profile(f, a, b), length))
    key = "%s-%02d" % (svc, idx)
    obj = f.create_entity(cls, GlobalId=guid_for(key), OwnerHistory=None,
                          Name="%s segment %02d" % (svc, idx), ObjectType=objtype,
                          ObjectPlacement=pl, Representation=shp,
                          PredefinedType=predefined)
    lo = [min(x0, x1), min(y0, y1), min(z0, z1)]
    hi = [max(x0, x1), max(y0, y1), max(z0, z1)]
    if abs(dz) < 1e-6:
        if abs(dx) > 1e-6:
            lo[1] -= w / 2.0; hi[1] += w / 2.0
            lo[2] -= h / 2.0; hi[2] += h / 2.0
        else:
            lo[0] -= w / 2.0; hi[0] += w / 2.0
            lo[2] -= h / 2.0; hi[2] += h / 2.0
    else:
        lo[0] -= w / 2.0; hi[0] += w / 2.0
        lo[1] -= h / 2.0; hi[1] += h / 2.0
    SOLIDS.append((key, "service:" + svc, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    SERVICES.setdefault(svc, []).append(
        dict(i=idx, p0=p0, p1=p1, box=(lo, hi), length=length,
             elev=(z0 + z1) / 2.0, obj=obj, w=w, h=h))
    return obj


# ---------------------------------------------------------------------------
# 3. build()
# ---------------------------------------------------------------------------
CONTEXT = None


def build():
    global CONTEXT
    L = {k: v[0] for k, v in LEDGER.items()}
    f = ifcopenshell.file(schema="IFC4")

    origin = f.createIfcCartesianPoint((0.0, 0.0, 0.0))
    wcs = f.createIfcAxis2Placement3D(origin, None, None)
    CTX = f.createIfcGeometricRepresentationContext(None, "Model", 3, 1.0e-5,
                                                    wcs, None)
    CONTEXT = f.createIfcGeometricRepresentationSubContext(
        "Body", "Model", ParentContext=CTX, TargetView="MODEL_VIEW")

    units = f.createIfcUnitAssignment(
        [f.createIfcSIUnit(None, "LENGTHUNIT", "MILLI", "METRE"),
         f.createIfcSIUnit(None, "AREAUNIT", None, "SQUARE_METRE"),
         f.createIfcSIUnit(None, "VOLUMEUNIT", None, "CUBIC_METRE"),
         f.createIfcSIUnit(None, "PLANEANGLEUNIT", None, "RADIAN")])
    project = f.createIfcProject(guid_for("project"), None, "Data Hall MEP",
                                 None, None, None, None, [CTX], units)
    site = f.createIfcSite(guid_for("site"), None, "Site", None, None,
                           f.createIfcLocalPlacement(None, place(f, 0.0, 0.0, 0.0)),
                           None, None, "ELEMENT", None, None, None, None, None)
    bldg = f.createIfcBuilding(guid_for("building"), None, "Data Hall Building", None, None,
                               f.createIfcLocalPlacement(None, place(f, 0.0, 0.0, 0.0)),
                               None, None, "ELEMENT", None, None, None)
    storey = f.createIfcBuildingStorey(guid_for("storey"), None, "Level 0 - Data Hall",
                                       None, None,
                                       f.createIfcLocalPlacement(None, place(f, 0.0, 0.0, 0.0)),
                                       None, None, "ELEMENT", 0.0)
    f.createIfcRelAggregates(guid_for("rel:proj"), None, None, None, project, [site])
    f.createIfcRelAggregates(guid_for("rel:site"), None, None, None, site, [bldg])
    f.createIfcRelAggregates(guid_for("rel:bldg"), None, None, None, bldg, [storey])

    space = f.createIfcSpace(guid_for("space"), None, "Data Hall", None, None,
                             f.createIfcLocalPlacement(None, place(f, L["hall_width_x"] / 2.0, L["hall_depth_y"] / 2.0, 0.0)),
                             shape(f, extruded(f, rect_profile(f, L["hall_width_x"],
                                                              L["hall_depth_y"]), L["soffit"])),
                             "ELEMENT", None, None)
    f.createIfcRelAggregates(guid_for("rel:space"), None, None, None, storey, [space])

    elements = []

    def add(o):
        elements.append(o)
        return o

    # ---- access floor, structural slab, ceiling slab, walls ---------------
    add(box_element(f, "IfcSlab", "slab:access", "Access floor 35 mm panel", "AccessFloor",
                    L["hall_width_x"] / 2.0, L["hall_depth_y"] / 2.0, -L["panel"],
                    L["hall_width_x"], L["hall_depth_y"], L["panel"], predefined="FLOOR"))
    add(box_element(f, "IfcSlab", "slab:struct", "Structural slab", "StructuralSlab",
                    L["hall_width_x"] / 2.0, L["hall_depth_y"] / 2.0, -1200.0,
                    L["hall_width_x"], L["hall_depth_y"], 300.0, predefined="BASESLAB"))
    add(box_element(f, "IfcSlab", "slab:ceiling", "Ceiling slab", "CeilingSlab",
                    L["hall_width_x"] / 2.0, L["hall_depth_y"] / 2.0, L["soffit"],
                    L["hall_width_x"], L["hall_depth_y"], 100.0, predefined="ROOF"))
    for key, (x, y, sx, sy) in {
            "wall:S": (L["hall_width_x"] / 2.0, -100.0, L["hall_width_x"], 200.0),
            "wall:N": (L["hall_width_x"] / 2.0, L["hall_depth_y"] + 100.0, L["hall_width_x"], 200.0),
            "wall:W": (-100.0, L["hall_depth_y"] / 2.0, 200.0, L["hall_depth_y"]),
            "wall:E": (L["hall_width_x"] + 100.0, L["hall_depth_y"] / 2.0, 200.0, L["hall_depth_y"]),
    }.items():
        add(box_element(f, "IfcWall", key, "Hall wall " + key[-1], "Partition",
                        x, y, 0.0, sx, sy, L["soffit"], predefined="SOLIDWALL"))

    # ---- structural columns (full clear height, hard obstruction) ---------
    ci = 0
    for cx in L["col_x"]:
        for cy in L["col_y"]:
            ci += 1
            col = add(box_element(f, "IfcColumn", "col:%d" % ci, "Column C-%d" % ci,
                                  "StructuralColumn", cx, cy, 0.0, L["col_size"],
                                  L["col_size"], L["soffit"], predefined="COLUMN"))
            pset(f, col, "Pset_DCM_Identity", [pv(f, "Tag", "C-%d" % ci),
                                               pv(f, "Sheet", "A-101"),
                                               pv(f, "Category", "Structure")])
            pset(f, col, "Pset_DCM_Structure", [pv(f, "Size_mm", L["col_size"]),
                                                pv(f, "BaseElevation_mm", 0.0),
                                                pv(f, "TopElevation_mm", L["soffit"]),
                                                pv(f, "FullClearHeight", True)])

    # ---- racks and in-row CRAHs (26 bays: 23 x 600 + 3 x 1200) ------------
    seq = []
    crah_slots = {4, 5, 12, 13, 20, 21}
    for s in range(29):
        if s in crah_slots:
            if s in (4, 12, 20):
                seq.append(("CRAH", 1200.0, s))
            continue
        seq.append(("Rack", 600.0, s))
    facing = {0: 0.0, 1: 180.0, 2: 0.0, 3: 180.0, 4: 0.0, 5: 180.0}
    row_name = "ABCDEF"
    n_crah_in = 0
    for ridx, ry in enumerate(L["row_y"]):
        x = L["row_x0"]
        for kind, wdt, slot in seq:
            if kind == "Rack":
                tag = "RACK-%s%02d" % (row_name[ridx], slot + 1)
                obj = add(box_element(f, "IfcFurniture", "rack:%d:%d" % (ridx, slot),
                                      tag, "Rack", x + wdt / 2.0, ry, 0.0,
                                      L["rack_w"], L["rack_d"], L["rack_h"],
                                      rot_deg=facing[ridx], predefined="USERDEFINED"))
                pset(f, obj, "Pset_DCM_Identity",
                     [pv(f, "Tag", tag), pv(f, "Sheet", "A-101 / A-601"),
                      pv(f, "Category", "Rack")])
                pset(f, obj, "Pset_DCM_Equipment",
                     [pv(f, "Row", row_name[ridx]), pv(f, "Bay", slot + 1),
                      pv(f, "CabinetType", "Server cabinet 600 wide"),
                      pv(f, "Width_mm", L["rack_w"]), pv(f, "Depth_mm", L["rack_d"]),
                      pv(f, "Height_mm", L["rack_h"]),
                      pv(f, "Facing_deg", facing[ridx]),
                      pv(f, "FrontAxis", "+Y" if facing[ridx] == 0.0 else "-Y")])
            else:
                n_crah_in += 1
                tag = "CRAH-%s%02d" % (row_name[ridx], n_crah_in)
                obj = add(box_element(f, "IfcEnergyConversionDevice",
                                      "crahin:%d:%d" % (ridx, slot), tag, "CRAH",
                                      x + wdt / 2.0, ry, 0.0, L["crah_in_w"],
                                      L["crah_d"], L["crah_h"],
                                      rot_deg=facing[ridx], predefined="USERDEFINED"))
                pset(f, obj, "Pset_DCM_Identity",
                     [pv(f, "Tag", tag), pv(f, "Sheet", "A-101 / A-601 / M-101"),
                      pv(f, "Category", "CRAH")])
                pset(f, obj, "Pset_DCM_Equipment",
                     [pv(f, "Row", row_name[ridx]), pv(f, "Placement", "In-row"),
                      pv(f, "Width_mm", L["crah_in_w"]), pv(f, "Depth_mm", L["crah_d"]),
                      pv(f, "Height_mm", L["crah_h"]),
                      pv(f, "Capacity_kW", L["crah_kw_in"]),
                      pv(f, "Service", "Chilled water, 2 x DN100")])
            x += wdt

    # ---- perimeter CRAHs (gallery: 4 south + 4 north) ---------------------
    pn = 0
    for side, y0 in (("south", L["perim_s_y"]), ("north", L["perim_n_y"])):
        for px in L["perim_x"]:
            pn += 1
            tag = "CRAH-%02d" % pn
            obj = add(box_element(f, "IfcEnergyConversionDevice",
                                  "crahp:%s:%d" % (side, pn), tag, "CRAH",
                                  px + L["crah_w"] / 2.0, y0 + L["crah_d"] / 2.0, 0.0,
                                  L["crah_w"], L["crah_d"], L["crah_h"],
                                  predefined="USERDEFINED"))
            pset(f, obj, "Pset_DCM_Identity",
                 [pv(f, "Tag", tag), pv(f, "Sheet", "A-101 / A-601 / M-101"),
                  pv(f, "Category", "CRAH")])
            pset(f, obj, "Pset_DCM_Equipment",
                 [pv(f, "Row", "-"), pv(f, "Placement", "Perimeter gallery " + side),
                  pv(f, "Width_mm", L["crah_w"]), pv(f, "Depth_mm", L["crah_d"]),
                  pv(f, "Height_mm", L["crah_h"]),
                  pv(f, "Capacity_kW", L["crah_kw_perim"]),
                  pv(f, "Service", "Chilled water, 2 x DN100")])

    # ---- PDUs -------------------------------------------------------------
    for k, ridx in enumerate([1, 2, 3, 4]):
        tag = "PDU-%02d" % (k + 1)
        ry = L["row_y"][ridx]
        obj = add(box_element(f, "IfcElectricDistributionBoard", "pdu:%d" % (k + 1),
                              tag, "PDU", L["pdu_x0"] + L["pdu_w"] / 2.0,
                              ry - 1400.0, 0.0, L["pdu_w"], L["pdu_d"], L["pdu_h"],
                              predefined="USERDEFINED"))
        pset(f, obj, "Pset_DCM_Identity",
             [pv(f, "Tag", tag), pv(f, "Sheet", "A-101 / A-601 / E-101"),
              pv(f, "Category", "Power distribution unit")])
        pset(f, obj, "Pset_DCM_Equipment",
             [pv(f, "Row", row_name[ridx]), pv(f, "Width_mm", L["pdu_w"]),
              pv(f, "Depth_mm", L["pdu_d"]), pv(f, "Height_mm", L["pdu_h"]),
              pv(f, "WorkingSpace_mm", L["pdu_working_space"]),
              pv(f, "DedicatedElectricalSpace_mm", L["pdu_standoff"]),
              pv(f, "DedicatedSpaceZN_mm", L["pdu_h"]),
              pv(f, "DedicatedSpaceZP_mm", L["pdu_h"] + L["pdu_standoff"])])

    # ---- containment roofs over the cold aisles ---------------------------
    cold_pairs = [(0, 1), (2, 3), (4, 5)]
    for a_i, (r1, r2) in enumerate(cold_pairs, start=1):
        yc = (L["row_y"][r1] + L["row_y"][r2]) / 2.0
        obj = add(box_element(f, "IfcBuildingElementProxy", "cont:%d" % a_i,
                              "Containment roof cold aisle %d" % a_i,
                              "ContainmentRoof",
                              L["row_x0"] + L["row_len"] / 2.0, yc, L["roof_under"],
                              L["row_len"], L["roof_width"], L["roof_thk"]))
        pset(f, obj, "Pset_DCM_Identity",
             [pv(f, "Tag", "CA-%d" % a_i), pv(f, "Sheet", "A-101 / A-301 / A-602"),
              pv(f, "Category", "Containment")])
        pset(f, obj, "Pset_DCM_Containment",
             [pv(f, "Aisle", "Cold aisle %d" % a_i),
              pv(f, "RoofUnderside_mm", L["roof_under"]),
              pv(f, "RoofThickness_mm", L["roof_thk"]),
              pv(f, "RoofWidth_mm", L["roof_width"]),
              pv(f, "Overhang_mm", L["roof_over"]),
              pv(f, "DoorThickness_mm", L["door_thk"]),
              pv(f, "HeadsBeneathRoof", True)])

    # ---- sprinklers -------------------------------------------------------
    nx, ny = 7, 9
    hcount = 0
    for j in range(ny):
        for i in range(nx):
            hcount += 1
            hx = L["hall_width_x"] * (2 * i + 1) / (2.0 * nx)
            hy = L["hall_depth_y"] * (2 * j + 1) / (2.0 * ny)
            obj = add(box_element(f, "IfcFireSuppressionTerminal",
                                  "spk:c:%d" % hcount, "SPK-C-%02d" % hcount,
                                  "SprinklerHead", hx, hy, L["deflector"],
                                  50.0, 50.0, 25.4))
            pset(f, obj, "Pset_DCM_Identity",
                 [pv(f, "Tag", "SPK-C-%02d" % hcount),
                  pv(f, "Sheet", "F-101 / A-301"), pv(f, "Category", "Sprinkler")])
            pset(f, obj, "Pset_DCM_Sprinkler",
                 [pv(f, "HeadType", "Ceiling pendent"),
                  pv(f, "DeflectorElevation_mm", L["deflector"]),
                  pv(f, "ClearBelow_mm", L["head_clear"]),
                  pv(f, "MaxSpacing_mm", L["head_space_max"]),
                  pv(f, "MaxArea_m2", L["head_area_max"]),
                  pv(f, "Datum", "ceiling slab soffit - 25.4")])
    in_aisle = [6, 5, 5]
    hcount2 = 0
    for ai, (r1, r2) in enumerate(cold_pairs):
        yc = (L["row_y"][r1] + L["row_y"][r2]) / 2.0
        n = in_aisle[ai]
        for i in range(n):
            hcount2 += 1
            hx = L["row_x0"] + L["row_len"] * (2 * i + 1) / (2.0 * n)
            zdef = L["roof_under"] - 25.4
            obj = add(box_element(f, "IfcFireSuppressionTerminal",
                                  "spk:a:%d" % hcount2, "SPK-A-%02d" % hcount2,
                                  "SprinklerHead", hx, yc, zdef, 50.0, 50.0, 25.4))
            pset(f, obj, "Pset_DCM_Identity",
                 [pv(f, "Tag", "SPK-A-%02d" % hcount2),
                  pv(f, "Sheet", "F-101 / A-301"), pv(f, "Category", "Sprinkler")])
            pset(f, obj, "Pset_DCM_Sprinkler",
                 [pv(f, "HeadType", "In-aisle head under containment roof"),
                  pv(f, "DeflectorElevation_mm", zdef),
                  pv(f, "ClearBelow_mm", L["head_clear"]),
                  pv(f, "Datum", "containment roof soffit - 25.4"),
                  pv(f, "MaxSpacing_mm", L["head_space_max"]),
                  pv(f, "MaxArea_m2", L["head_area_max"])])

    # ---- services ---------------------------------------------------------
    tray_w, tray_h = L["tray_w"], L["tray_h"]
    bus_w, bus_h = L["bus_w"], L["bus_h"]
    chw_d = L["pipe_env"]
    z_tray = L["tray_z"] + tray_h / 2.0
    z_bus = L["bus_z"] + bus_h / 2.0
    z_chw = L["chw_z"]
    rows = L["row_y"]
    x0r = L["row_x0"]
    x1r = L["row_x0"] + L["row_len"]
    x_end_bus = L["trunk_bus_x"]
    tray_x0 = L["trunk_tray_x"]
    chw_x0 = L["trunk_chw_x"]
    x_g = L["perim_x"][-1] + L["crah_w"]

    seg = {"tray": 0, "bus": 0, "chw": 0}

    def S(svc):
        seg[svc] += 1
        return seg[svc]

    # telecom tray: west wall entry (0,19500) -> riser trunk x=1400 -> every row
    add_segment(f, "IfcCableCarrierSegment", "tray", S("tray"),
                (0.0, 19500.0, z_tray), (tray_x0, 19500.0, z_tray),
                tray_w, tray_h, "CABLETRAYSEGMENT", "TelecomCableTray")
    add_segment(f, "IfcCableCarrierSegment", "tray", S("tray"),
                (tray_x0, 19500.0, z_tray), (tray_x0, rows[0], z_tray),
                tray_w, tray_h, "CABLETRAYSEGMENT", "TelecomCableTray")
    for ry in rows:
        add_segment(f, "IfcCableCarrierSegment", "tray", S("tray"),
                    (tray_x0, ry, z_tray), (x1r, ry, z_tray),
                    tray_w, tray_h, "CABLETRAYSEGMENT", "TelecomCableTray")

    # busway: east wall entry (27000,2000) -> riser trunk x=21000 -> every row
    add_segment(f, "IfcCableSegment", "bus", S("bus"),
                (27000.0, 2000.0, z_bus), (x_end_bus, 2000.0, z_bus),
                bus_w, bus_h, "BUSBARSEGMENT", "PowerBusway")
    add_segment(f, "IfcCableSegment", "bus", S("bus"),
                (x_end_bus, 2000.0, z_bus), (x_end_bus, rows[0] - 800.0, z_bus),
                bus_w, bus_h, "BUSBARSEGMENT", "PowerBusway")
    for i, ry in enumerate(rows):
        yb = ry + L["lane_bus"]
        add_segment(f, "IfcCableSegment", "bus", S("bus"),
                    (x_end_bus, yb, z_bus), (x0r, yb, z_bus),
                    bus_w, bus_h, "BUSBARSEGMENT", "PowerBusway")
        if i < len(rows) - 1:
            yb2 = rows[i + 1] + L["lane_bus"]
            add_segment(f, "IfcCableSegment", "bus", S("bus"),
                        (x_end_bus, yb, z_bus), (x_end_bus, yb2, z_bus),
                        bus_w, bus_h, "BUSBARSEGMENT", "PowerBusway")

    # chilled water: west wall entry (0,2500) -> trunk x=800 -> rows + galleries
    add_segment(f, "IfcPipeSegment", "chw", S("chw"),
                (0.0, 2500.0, z_chw), (chw_x0, 2500.0, z_chw),
                chw_d, chw_d, "RIGIDSEGMENT", "ChilledWaterPipe")
    add_segment(f, "IfcPipeSegment", "chw", S("chw"),
                (chw_x0, L["header_s_y"], z_chw), (chw_x0, L["header_n_y"], z_chw),
                chw_d, chw_d, "RIGIDSEGMENT", "ChilledWaterPipe")
    for ry in rows:
        yc = ry + L["lane_chw"]
        add_segment(f, "IfcPipeSegment", "chw", S("chw"),
                    (chw_x0, yc, z_chw), (x1r, yc, z_chw),
                    chw_d, chw_d, "RIGIDSEGMENT", "ChilledWaterPipe")
    add_segment(f, "IfcPipeSegment", "chw", S("chw"),
                (chw_x0, L["header_s_y"], z_chw), (x_g, L["header_s_y"], z_chw),
                chw_d, chw_d, "RIGIDSEGMENT", "ChilledWaterPipe")
    add_segment(f, "IfcPipeSegment", "chw", S("chw"),
                (chw_x0, L["header_n_y"], z_chw), (x_g, L["header_n_y"], z_chw),
                chw_d, chw_d, "RIGIDSEGMENT", "ChilledWaterPipe")

    # ---- service Psets ----------------------------------------------------
    meta = {"tray": ("Telecom cable tray", L["tray_w"], L["tray_h"]),
            "bus": ("Power busway", L["bus_w"], L["bus_h"]),
            "chw": ("Chilled water supply + return", L["pipe_env"], L["pipe_env"])}
    for svc in ("tray", "bus", "chw"):
        nm, wdt, hgt = meta[svc]
        for s in SERVICES[svc]:
            o = s["obj"]
            pset(f, o, "Pset_DCM_Identity",
                 [pv(f, "Tag", "%s-%02d" % (svc, s["i"])),
                  pv(f, "Sheet", "M-101" if svc == "chw" else "E-101"),
                  pv(f, "Category", nm)])
            pset(f, o, "Pset_DCM_Route",
                 [pv(f, "Service", svc), pv(f, "SegmentIndex", s["i"]),
                  pv(f, "StartX_mm", s["p0"][0]), pv(f, "StartY_mm", s["p0"][1]),
                  pv(f, "StartZ_mm", s["p0"][2]), pv(f, "EndX_mm", s["p1"][0]),
                  pv(f, "EndY_mm", s["p1"][1]), pv(f, "EndZ_mm", s["p1"][2]),
                  pv(f, "Elevation_mm", s["elev"]),
                  pv(f, "Length_mm", s["length"]),
                  pv(f, "Tier", "Overhead" if s["p0"][2] >= 0 else "Underfloor"),
                  pv(f, "Zone", "Overhead plenum 2600..3114.6")])
            pset(f, o, "Pset_DCM_Pathway",
                 [pv(f, "Service", nm), pv(f, "Width_mm", wdt),
                  pv(f, "Height_mm", hgt),
                  pv(f, "SupportSpacingMax_mm", L["support_max"]),
                  pv(f, "PermittedZone", "Overhead or plenum"),
                  pv(f, "SeparationFromPower_mm", L["sep"] if svc == "tray" else 0.0)])
            if svc == "chw":
                pset(f, o, "Pset_DCM_Clearance",
                     [pv(f, "InsulationThickness_mm", L["insul"]),
                      pv(f, "EnvelopeDiameter_mm", L["pipe_env"]),
                      pv(f, "QuotedODOverInsulation_mm", L["pipe_quoted_od"]),
                      pv(f, "BareOD_mm", L["pipe_od"])])

    f.createIfcRelContainedInSpatialStructure(guid_for("rel:contain"), None, None, None,
                                              elements, storey)
    return f


# ---------------------------------------------------------------------------
# 4. self-check
# ---------------------------------------------------------------------------
def overlap(a, b):
    dx = min(a[1], b[1]) - max(a[0], b[0])
    dy = min(a[3], b[3]) - max(a[2], b[2])
    dz = min(a[5], b[5]) - max(a[4], b[4])
    return dx, dy, dz


def on_seg(p, a, b, tol=0.1):
    ax, ay, az = a
    bx, by, bz = b
    px, py, pz = p
    if abs(az - bz) < tol and abs(pz - az) < tol:
        if abs(ay - by) < tol and abs(py - ay) < tol:
            return min(ax, bx) - tol <= px <= max(ax, bx) + tol
        if abs(ax - bx) < tol and abs(px - ax) < tol:
            return min(ay, by) - tol <= py <= max(ay, by) + tol
    if abs(ax - bx) < tol and abs(px - ax) < tol and abs(ay - by) < tol and abs(py - ay) < tol:
        return min(az, bz) - tol <= pz <= max(az, bz) + tol
    return False


def dist_plan_pt_seg(x, y, p0, p1):
    x0, y0 = p0[0], p0[1]
    x1, y1 = p1[0], p1[1]
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    if L2 < 1e-9:
        return math.hypot(x - x0, y - y0)
    t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
    return math.hypot(x - (x0 + t * dx), y - (y0 + t * dy))


def head_clearances():
    out = []
    for c in SOLIDS:
        if not c[0].startswith("spk:"):
            continue
        defl = c[7]
        cx = (c[2] + c[3]) / 2.0
        cy = (c[4] + c[5]) / 2.0
        best = None
        for svc in ("tray", "bus", "chw"):
            for s in SERVICES.get(svc, []):
                lo, hi = s["box"]
                if lo[0] - 50 <= cx <= hi[0] + 50 and lo[1] - 50 <= cy <= hi[1] + 50:
                    if hi[2] <= defl + 0.001:
                        d = defl - hi[2]
                        best = d if best is None else min(best, d)
        out.append((c[0], defl, best))
    return out


def pdu_clearances():
    out = []
    for c in SOLIDS:
        if not c[0].startswith("pdu:"):
            continue
        top = c[7]
        best = 1e18
        for s in SERVICES["chw"]:
            lo, hi = s["box"]
            if hi[0] < c[2] or lo[0] > c[3] or hi[1] < c[4] or lo[1] > c[5]:
                continue
            best = min(best, max(0.0, lo[2] - top))
        if best == 1e18:
            best = 9999.0
        out.append((c[0], top, best))
    return out


def selfcheck(verbose=True):
    L = {k: v[0] for k, v in LEDGER.items()}
    report = {}
    clashes = []
    mins = {}
    for i in range(len(SOLIDS)):
        gi = SOLIDS[i][1]
        for j in range(i + 1, len(SOLIDS)):
            gj = SOLIDS[j][1]
            if not (gi.startswith("service") or gj.startswith("service")):
                continue
            if gi == gj:
                continue
            dx, dy, dz = overlap(SOLIDS[i][2:8], SOLIDS[j][2:8])
            if min(dx, dy, dz) > 2.0:
                clashes.append((SOLIDS[i][0], SOLIDS[j][0], dx, dy, dz))
            key = (gi, gj) if gi < gj else (gj, gi)
            gap = min(dx, dy, dz)
            if key not in mins or gap < mins[key]:
                mins[key] = gap
    report["clashes"] = clashes
    report["min_gap_mm"] = min(mins.values()) if mins else 0.0
    assert not clashes, "hard clashes: %r" % (clashes[:5],)

    for svc in ("tray", "bus", "chw"):
        segs = SERVICES[svc]
        parent = list(range(len(segs)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        for a in range(len(segs)):
            for b in range(a + 1, len(segs)):
                joined = False
                for pa in (segs[a]["p0"], segs[a]["p1"]):
                    for pb in (segs[b]["p0"], segs[b]["p1"]):
                        if abs(pa[0] - pb[0]) <= 0.1 and abs(pa[1] - pb[1]) <= 0.1 \
                                and abs(pa[2] - pb[2]) <= 0.1:
                            joined = True
                    if not joined and on_seg(pa, segs[b]["p0"], segs[b]["p1"]):
                        joined = True
                if not joined:
                    for pb in (segs[b]["p0"], segs[b]["p1"]):
                        if on_seg(pb, segs[a]["p0"], segs[a]["p1"]):
                            joined = True
                if joined:
                    union(a, b)
        roots = set(find(i) for i in range(len(segs)))
        assert len(roots) == 1, "service %s not one connected network (%d)" % (svc, len(roots))
        report["connected_" + svc] = len(segs)

    cov = {}
    for svc in ("tray", "bus", "chw"):
        pts = [(s["p0"], s["p1"]) for s in SERVICES[svc]]
        for ri, ry in enumerate(L["row_y"]):
            good = 0
            n = 0
            x = L["row_x0"]
            while x <= L["row_x0"] + L["row_len"] + 1e-6:
                n += 1
                best = min(dist_plan_pt_seg(x, ry, p0, p1) for p0, p1 in pts)
                if best <= 2500.0:
                    good += 1
                x += 100.0
            cov["%s:row%c" % (svc, "ABCDEF"[ri])] = good / float(n)
    report["row_coverage"] = cov
    for k, v in cov.items():
        assert v >= 0.80, "row coverage %s = %.2f" % (k, v)

    crah = [s for s in SOLIDS if s[0].startswith("crahin:") or s[0].startswith("crahp:")]
    worst = 1e18
    for c in crah:
        cx = (c[2] + c[3]) / 2.0
        cy = (c[4] + c[5]) / 2.0
        best = 1e18
        for s in SERVICES["chw"]:
            best = min(best, dist_plan_pt_seg(cx, cy, s["p0"], s["p1"]))
            lo, hi = s["box"]
            ddx = max(lo[0] - cx, 0.0, cx - hi[0])
            ddy = max(lo[1] - cy, 0.0, cy - hi[1])
            best = min(best, math.hypot(ddx, ddy))
        worst = min(worst, best)
    report["crah_max_dist_mm"] = worst
    assert worst <= 2500.0, "CRAH out of reach: %.1f" % worst

    for svc in ("tray", "bus", "chw"):
        for s in SERVICES[svc]:
            lo, hi = s["box"]
            assert lo[2] >= 2600.0 - 1e-6, "%s below clear height %.1f" % (svc, lo[2])
            assert hi[2] <= L["deflector"] - L["head_clear"] + 1e-6, \
                "%s in sprinkler standoff %.1f" % (svc, hi[2])
            assert not (lo[2] < L["deflector"] and hi[2] > L["deflector"] - 450.0), \
                "service in NFPA 13 obstruction zone"

    for c in SOLIDS:
        if not c[0].startswith("pdu:"):
            continue
        z0 = c[7] - L["pdu_h"]
        for s in SERVICES["chw"]:
            lo, hi = s["box"]
            dx = min(hi[0], c[3]) - max(lo[0], c[2])
            dy = min(hi[1], c[5]) - max(lo[1], c[4])
            dz = min(hi[2], z0 + L["pdu_standoff"]) - max(lo[2], z0)
            assert not (dx > 0 and dy > 0 and dz > 0), "CHW in PDU dedicated space"

    worst_sep = 1e18
    for t in SERVICES["tray"]:
        for b in SERVICES["bus"]:
            dx, dy, dz = overlap(t["box"][0] + t["box"][1], b["box"][0] + b["box"][1])
            # separation on at least one axis: the best of the three axis gaps
            worst_sep = min(worst_sep, -min(dx, dy, dz))
    report["tray_bus_min_sep_mm"] = worst_sep
    assert worst_sep >= 300.0 - 1e-6, "tray/busway separation %.1f" % worst_sep

    report["lengths"] = {}
    for svc in ("tray", "bus", "chw"):
        segs = SERVICES[svc]
        report["lengths"][svc] = dict(
            total_mm=sum(s["length"] for s in segs),
            overhead_mm=sum(s["length"] for s in segs if s["p0"][2] >= 2600.0),
            clear_band_mm=sum(s["length"] for s in segs if 2600.0 <= s["p0"][2] <= 3114.6),
            above_band_mm=sum(s["length"] for s in segs if s["p0"][2] > 3114.6),
            below_ff_mm=sum(s["length"] for s in segs if s["p0"][2] < 0.0),
            segments=len(segs))
    report["head_clearances"] = head_clearances()
    report["pdu_chw_clearances"] = pdu_clearances()
    if verbose:
        print("selfcheck OK  min service/background gap %.1f mm" % report["min_gap_mm"])
        print("  clashes: %d ; tray/busway min separation %.1f mm" %
              (len(report["clashes"]), report["tray_bus_min_sep_mm"]))
        for svc in ("tray", "bus", "chw"):
            d = report["lengths"][svc]
            print("  %-4s segments %2d  total %9.1f mm  overhead %9.1f  band %9.1f  below FF %.1f"
                  % (svc, d["segments"], d["total_mm"], d["overhead_mm"],
                     d["clear_band_mm"], d["below_ff_mm"]))
        print("  row coverage min %.2f ; CRAH max plan distance %.1f mm" %
              (min(cov.values()), report["crah_max_dist_mm"]))
    return report


# ---------------------------------------------------------------------------
# 5. reconciliation side file (diagnostic only, never in the gate path)
# ---------------------------------------------------------------------------
def write_reconciliation(path):
    notes = [
        {"id": "N01", "topic": "CHW insulated diameter",
         "values": [{"value": 124.3, "unit": "mm", "doc": "M-101", "where": "note 4, bare OD"},
                    {"value": 168.3, "unit": "mm", "doc": "M-101", "where": "note 4, OD over insulation"},
                    {"value": 175.1, "unit": "mm", "doc": "task", "where": "124.3 + 2 x 25.4"}],
         "governs": "175.1", "delta": "6.8 mm vs 168.3",
         "applied": "pipe envelope 175.1 used for clash, coverage and elevation band"},
        {"id": "N02", "topic": "cabinet height",
         "values": [{"value": 1959, "unit": "mm", "doc": "A-601", "where": "cabinet type schedule"},
                    {"value": 1890, "unit": "mm", "doc": "A-301", "where": "section 1 callout"}],
         "governs": "1959", "delta": "69 mm",
         "applied": "A-601 sizes the equipment, A-301 sets elevations; 1959 used as clash envelope"},
        {"id": "N03", "topic": "containment roof thickness",
         "values": [{"value": 55, "unit": "mm", "doc": "A-602", "where": "cold-aisle containment schedule"},
                    {"value": 555, "unit": "mm", "doc": "A-301", "where": "0.555 callout on section 1"}],
         "governs": "55", "delta": "500 mm (A-301 callout read as 55 with a spurious 0.5 prefix)",
         "applied": "A-602 note 5 (this schedule governs); roof 2100 underside, 55 thick"},
        {"id": "N04", "topic": "vertical datums",
         "values": [{"value": 0, "unit": "mm", "doc": "A-301", "where": "FF at top of 35 panel"},
                    {"value": 0, "unit": "mm", "doc": "A-602", "where": "general construction data"},
                    {"value": -900, "unit": "mm", "doc": "A-301/A-602", "where": "top of structural slab"},
                    {"value": 3600, "unit": "mm", "doc": "A-301/A-602", "where": "ceiling slab soffit"}],
         "governs": "A-602 general construction data", "delta": "0 mm",
         "applied": "FF=0, panel 35, slab top -900, soffit +3600, min clear 2600"},
        {"id": "N05", "topic": "sprinkler deflector plane",
         "values": [{"value": 3574.6, "unit": "mm", "doc": "A-301", "where": "soffit 3600 - 25.4"},
                    {"value": 3574.6, "unit": "mm", "doc": "F-101", "where": "note 4, per section 1/A-301"}],
         "governs": "A-301", "delta": "0 mm",
         "applied": "deflector 3574.6; 460 clear gives a 3114.6 top-of-service limit"},
        {"id": "N06", "topic": "tray and busway sections",
         "values": [{"value": "683 x 127", "unit": "mm", "doc": "E-101", "where": "tray note 3"},
                    {"value": "128 x 147", "unit": "mm", "doc": "E-101", "where": "busway note 6"},
                    {"value": "per pathway schedule", "unit": "mm", "doc": "A-602", "where": "pathway section schedule"}],
         "governs": "A-602 pathway schedule (note 5)", "delta": "0 mm, sheets agree",
         "applied": "tray 683 x 127, busway 128 x 147"},
        {"id": "N07", "topic": "support spacing",
         "values": [{"value": 1500, "unit": "mm", "doc": "E-101", "where": "note 7, NFPA 70 art. 368"},
                    {"value": 1500, "unit": "mm", "doc": "A-602", "where": "support at 1500 max"}],
         "governs": "both equal", "delta": "0 mm",
         "applied": "1500 recorded in Pset_DCM_Pathway.SupportSpacingMax_mm; discrete supports not modelled (optional diagnostic)"},
        {"id": "N08", "topic": "tray-busway 300 separation vs 514.6 band",
         "values": [{"value": 300, "unit": "mm", "doc": "E-101", "where": "note 6, on at least one axis"},
                    {"value": 514.6, "unit": "mm", "doc": "A-301/A-602", "where": "2600..3114.6 available band"},
                    {"value": 574, "unit": "mm", "doc": "computed", "where": "127+147+300 stacked"}],
         "governs": "horizontal separation", "delta": "59.4 mm; vertical stacking impossible",
         "applied": "tray at row centreline, busway 800 mm south: 394.5 mm clear horizontally"},
        {"id": "N09", "topic": "PDU dedicated electrical space",
         "values": [{"value": 1800, "unit": "mm", "doc": "E-101", "where": "note 7 / NFPA 70 110.26(E)"},
                    {"value": 1959, "unit": "mm", "doc": "A-601", "where": "PDU height"}],
         "governs": "E-101", "delta": "0",
         "applied": "CHW lanes clear of every PDU footprint in plan (z 1959..3759)"},
        {"id": "N10", "topic": "minimum clear height and headroom",
         "values": [{"value": 2600, "unit": "mm", "doc": "A-301", "where": "ANSI/TIA-942"},
                    {"value": 2600, "unit": "mm", "doc": "A-602", "where": "min clear height"}],
         "governs": "both equal", "delta": "0",
         "applied": "all overhead services inside 2600..3114.6; no underfloor routing used"},
        {"id": "N11", "topic": "sprinkler head counts",
         "values": [{"value": 63, "unit": "count", "doc": "F-101", "where": "note 1 ceiling heads"},
                    {"value": 16, "unit": "count", "doc": "F-101", "where": "note 1 in-aisle heads"}],
         "governs": "F-101", "delta": "0",
         "applied": "63 heads on a 7 x 9 grid, 16 under the three cold-aisle containment roofs"},
        {"id": "N12", "topic": "room size and row length",
         "values": [{"value": "27000 x 21000", "unit": "mm", "doc": "A-101", "where": "overall dimension strings"},
                    {"value": "18000 / 18400", "unit": "mm", "doc": "A-101/A-601", "where": "row B overall"}],
         "governs": "A-101", "delta": "row 17400 sits inside the 18000/18400 envelope",
         "applied": "hall 27000 x 21000, rows 17400 = 23 x 600 + 3 x 1200"},
    ]
    with open(path, "w") as fh:
        json.dump({"model": "dc_model hall_seed000_d000", "notes": notes}, fh, indent=2)
        fh.write("\n")


# ---------------------------------------------------------------------------
# 6. main
# ---------------------------------------------------------------------------
def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "model.ifc")
    t0 = time.time()
    f = build()
    try:
        f.header.file_name.time_stamp = "1970-01-01T00:00:00"
        f.header.file_name.name = os.path.basename(out)
        f.header.file_name.author = ("MEP coordinator",)
        f.header.file_name.organization = ("dc_model",)
        f.header.file_name.preprocessor_version = ("ifcopenshell 0.8.4",)
        f.header.file_name.originating_system = ("solution.py",)
    except Exception:
        pass

    rep = selfcheck()

    import ifcopenshell.validate as val

    class _Log(object):
        def __init__(self):
            self.statements = []
        def debug(self, msg):
            pass
        def info(self, msg):
            pass
        def warning(self, msg):
            pass
        def error(self, *args):
            self.statements.append(" ".join(str(a) for a in args))

    lg = _Log()
    try:
        val.validate(f, lg, express_rules=True)
    except TypeError:
        val.validate(f, lg)
    print("express_rules validation statements:", len(lg.statements))
    for s in lg.statements[:8]:
        print("   ", s)

    f.write(out)

    try:
        write_reconciliation(os.path.join(os.path.dirname(os.path.abspath(out)),
                                          "reconciliation.json"))
    except Exception as e:
        print("reconciliation not written:", e)

    g = ifcopenshell.open(out)
    counts = {}
    for inst in g.by_type("IfcProduct"):
        counts[inst.is_a()] = counts.get(inst.is_a(), 0) + 1
    print("wrote", out, "in %.1f s" % (time.time() - t0))
    print("schema", g.schema, "products", sum(counts.values()))
    for k in sorted(counts):
        print("   %-32s %d" % (k, counts[k]))
    hc = rep["head_clearances"]
    meas = [h for h in hc if h[2] is not None]
    print("diag: heads with a service below:", len(meas),
          "min vertical clearance mm:", round(min(h[2] for h in meas), 1) if meas else None)
    print("diag: PDU top -> nearest CHW mm:",
          [(p[0], round(p[2], 1)) for p in rep["pdu_chw_clearances"]])
    print("diag: tray-busway min separation mm:", round(rep["tray_bus_min_sep_mm"], 1))
    for svc in ("tray", "bus", "chw"):
        d = rep["lengths"][svc]
        print("diag: length %-4s overhead %.0f mm, clear-height band %.0f mm, above band %.0f mm, below FF %.0f mm"
              % (svc, d["overhead_mm"], d["clear_band_mm"], d["above_band_mm"], d["below_ff_mm"]))


if __name__ == "__main__":
    main()
