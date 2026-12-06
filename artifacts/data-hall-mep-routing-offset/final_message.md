Done. Three deliverables in `output/`:

**`output/solution.py`** (self-contained, 6.5 s headless, stdlib+ifcopenshell only, all drawing data baked in as literals). Builds the hall, then routes, then clash/connectivity/coverage-checks itself before writing.
**`output/model.ifc`** (IFC4, 489 products, `express_rules=True` → 0 issues, geometry byte-identical across runs; only the header timestamp differs).
**`output/reconciliation.json`** — 38 extracted notes (A-101/301/601/602/M-101/E-101/F-101) with how each was applied, the routing decision, and the full self-check report.

Key result: A-602 governs over A-301 (soffit +3050, deflector +3024.6, 460 standoff → standoff bottom 2564.6 < 2600 clear height ⇒ "no overhead pathway zone in this hall"), so all three trunks run in the 565 mm under-floor plenum, tiered 20 mm below the panel underside (tray top −55, busway top −232, CHW centre −500 with 168.3 mm insulated OD), with explicit vertical drops/terminations. Lengths: tray 106.7 m, busway 104.5 m, CHW 309.3 m; 100 % below FF, 0 % overhead. Counts: 94 racks, 104 heads (94 ceiling + 10 in-aisle), 6 full-height columns, 18 CRAHs (incl. 4 perimeter + 3 N-row), 4 PDUs, 47 route segments, 155 supports, 44 drops. Self-check: 0 clashes, 1 connected component per service, 100 % row coverage for all three services, every CRAH ≤ 500 mm from CHW, tray/busway parallel separation 304.5 mm.

Contract:
R1 racks (94, on 600 tiles, correct N/S facings), columns, CRAHs, PDUs, access floor, containment roofs/doors, 104 heads — `main()` + layout tables; counts printed by the run and re-checked in `selfcheck`.
R2 three services as straight axis-aligned segments, one per direction/tier change — `build_routes()`; 47 segments.
R3/R4 tray & busway header under every row A–D; CHW headers per row plus gallery branches to perimeter and N-row CRAHs — `build_routes()`, `coverage` = 1.0, `chw_to_crah_mm` all ≤ 500.
R5 zero hard clashes (2 mm) — in-script AABB audit, `output/reconciliation.json → self_check.clashes` = 0.
R6 columns FF→soffit (`COL_Z0/COL_Z1`, `Pset_DCM_Column.RunsFullClearHeight`).
R7 one connected network per service reaching its entry — `selfcheck` connectivity (tray/busway/chw = 1 component), CHW pair joined by `CHW-MANIFOLD-01`.
R8 ≥80 % row coverage within 2500 — `self_check.coverage` = 1.0 for all 12 row/service pairs.
R9 CHW ≤2500 of every CRAH — `self_check.chw_to_crah_mm`.
R10 2600 headroom — nothing is routed above FF; `self_check.highest_service_top_mm` is negative.
R11/R12 460 below deflector and NFPA 13 450 — nothing overhead under any head; `Pset_DCM_Sprinkler` records it per head.
R13 heads under >1200 wide obstruction (1530 containment roofs) — 10 in-aisle heads `SPR-A-*`.
R14 300 tray/busway — 304.5 mm on Y (`Pset_DCM_Tray.MinSeparationToBusway_mm`, `self_check.tray_busway_min_separation_mm`).
R15 no CHW in the 1800 PDU space — CHW entirely below FF; `Pset_DCM_PDU.CHWClearanceAbove_mm` = 2415.9.
R16 25.4 insulation in clashes — clash envelope OD 168.3 (`Pset_DCM_CHW.ClashOD_mm`).
R17 under-floor plenum used — `UNDERFLOOR-PLENUM` space, all tiers inside −600…−35.
R18 IFC4 via ifcopenshell 0.8.4.post1 (+numpy absent, stdlib only).
R19 mm project units, placements in metres — `IfcSIUnit LENGTHUNIT MILLI METRE`; max |coordinate| = 25.05.
R20 2D profile points only — `profile()` builds 2-point `IfcCartesianPoint`s.
R21 IfcProject→Site→Building→Storey→Spaces — three `IfcRelAggregates` + `IfcRelContainedInSpatialStructure`.
R22 exact classes — 94 × `IfcFurniture/USERDEFINED/"Rack"`, `IfcColumn`, `IfcUnitaryEquipment`, `IfcElectricDistributionBoard`, `IfcCableCarrierSegment` (CABLELADDERSEGMENT), `IfcCableSegment`, `IfcPipeSegment`, `IfcFireSuppressionTerminal/SPRINKLER`, `IfcCovering`, `IfcSlab`, `IfcBuildingElementProxy`.
R23 Pset_DCM_* — AccessFloor, Slab, Space, Column, Rack, CRAH, PDU, Containment, Sprinkler, Route, Tray, Busway, CHW, Support, Drop.
R24 facings rotated about the footprint centre — `face_refdir()` + `centre=(x,y)` in every rack/CRAH box, `FacingRotation_deg` property.
R25 `express_rules=True` run before submission — `write_ifc_and_log()`, 0 issues.
R26 headless 300 s, deterministic — 6.5 s; identical body across runs.
R27 no PNG reads — all values are literals with sheet citations in the module docstring.
R28 `output/solution.py`, writes `sys.argv[1]` (default `output/model.ifc`).
R29 per-head clearances — `Pset_DCM_Sprinkler.ClearanceToTray/Busway/CHW/GoverningClearance_mm`.
R30 per-PDU CHW clearance — `Pset_DCM_PDU.CHWClearanceAbove_mm`.
R31 per tray–busway pair separation — `Pset_DCM_Tray/Busway.MinSeparationToBusway_mm` (304.5, ≥300).
R32 under-floor vs overhead split — `LongitudinalLengthUnderFloor_m` / `…Overhead_m` on every segment pset + `self_check.lengths_mm`.
R33 unambiguous elevation per segment — `Pset_DCM_Route.ElevationFromFF_mm/_m`, `ElevationBand = below_FF`, `Zone`, `Tier`.
R34 support spacing — 155 `IfcBuildingElementProxy` `BuswaySupport`/`TrayHanger` at 1400 < 1500 max, `Pset_DCM_Support.Spacing_mm`/`MaxUnsupportedSpan_mm`.
R35 drops/terminations — 44 proxies with ObjectType `Drop`/`Termination`, `Pset_DCM_Drop.Serves`.
R36 `output/reconciliation.json` — written next to the IFC, 38 notes with applied/not-applied and reasons.

One caveat worth flagging: A-301's soffit (+3090) disagrees with A-602's (+3050); I followed A-602's "this schedule governs" note and logged the conflict in the reconciliation file.