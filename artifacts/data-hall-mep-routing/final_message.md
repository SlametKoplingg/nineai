Done. Deliverables are written under `output/` and verified by re-opening them.

**Deliverables**
- `output/solution.py` (≈1000 lines, self-contained): `LEDGER` of every value read off the seven sheets (with source sheet), `build()` (spatial structure → hall background → three services → Psets), `selfcheck()` (clash, connectivity, row/CRAH coverage, elevation/standoff, PDU keep-out, tray–busway separation, lengths) run in memory before writing, `main()` writes one IFC4 file to `sys.argv[1]` (default `model.ifc`) as its last action.
- `output/model.ifc` — 296 products: 138 `IfcFurniture` racks, 26 `IfcEnergyConversionDevice` CRAHs (18 in-row + 8 perimeter), 4 `IfcColumn`, 4 `IfcElectricDistributionBoard`, 3 `IfcSlab`, 4 `IfcWall`, 3 containment roofs, 79 `IfcFireSuppressionTerminal` (63 ceiling + 16 in-aisle), 8 tray + 13 busway + 10 CHW segments.
- `output/reconciliation.json` — 12 numeric notes with both records, governing choice and delta.

**Key results (from the run)**: express-rules validation statements: 0; hard clashes 0; each service one connected network; row coverage min 1.00 for all three services on all six rows; max CRAH plan distance 462.5 mm; tray–busway separation ≥ 394.5 mm horizontally (vertical stacking 127+147+300 = 574 > 514.6 mm band, so horizontal governs, logged); overhead band 2600–3114.6 mm used by all segments (0 mm below FF, 0 mm above band); PDU-top→CHW ≥ 703.4 mm; ceiling-head clearance 460 mm kept (service tops ≤ 3107 vs deflector 3574.6); run time ≈ 11 s; byte-identical on repeat runs to the same path.

**Contract**
- R1: `output/solution.py`, builds with ifcopenshell, `sys.argv[1]` default `output/model.ifc`.
- R2: imports limited to ifcopenshell (+ `ifcopenshell.validate`), hashlib/json/math/os/sys/time; no numpy needed.
- R3: `IfcUnitAssignment` = MILLI/METRE; every placement translation is mm/1000 (single `place()` helper).
- R4: profiles are 2‑D `IfcPolyline` points only, extruded along local +Z.
- R5: IfcProject→Site→Building→Storey→(Space), classes per typing table (racks `IfcFurniture/USERDEFINED/"Rack"`, etc.).
- R6: `Pset_DCM_Identity/Equipment/Structure/Containment/Sprinkler/Pathway/Route/Clearance` on every element.
- R7: facing = 0/180° about the footprint centre (`IfcLocalPlacement` rotation), centre invariant.
- R8: `ifcopenshell.validate(..., express_rules=True)` before write — 0 statements.
- R9: headless, ~11 s, deterministic (identical sha256 on repeat to same path), no network.
- R10: no PNG read at run time; literals in `LEDGER`; `grep -c "input/"` = 0.
- R11: hall rebuilt (racks with facings, columns full height, CRAHs, PDUs, access floor, containment roofs, 79 heads).
- R12: three services from the M-101/E-101 entries (west CHW, west telecom, east busway).
- R13: all segments straight/axis-aligned, one element per direction/tier change (8/13/10 segments).
- R14: tray and busway run the full length above every row (coverage 1.00).
- R15: CHW row headers plus north/south gallery headers within 462.5 mm of every CRAH.
- R16: selfcheck clash pass over all service×background and service×service pairs, 2 mm rule, 0 clashes.
- R17: union-find endpoint/T-joint graph → one component per service containing its entry.
- R18: per-row 100 mm sampling, 100 % of samples within 2500 mm for all three services.
- R19: CRAH coverage check in `selfcheck` (max 462.5 mm ≤ 2500).
- R20: all overhead envelopes ≥ 2600 mm.
- R21: service tops 3107 ≤ 3574.6−460 = 3114.6; NFPA 13 450 mm zone asserted empty.
- R22: 16 in-aisle heads under the three containment roofs; runs are 683/175 mm < 1200 mm, so no head required beneath (logged).
- R23: tray/busway 394.5 mm horizontal clear at row lanes; trunks separated in X.
- R24: CHW lanes kept out of every PDU footprint over z 1959–3759 (asserted).
- R25: 175.1 mm envelope (124.3 + 2×25.4) used in all clash/coverage geometry.
- R26: under-floor plenum available but unused (0 mm below FF, reported).
- R27: single spine + full-row runs, no backtracking; lengths 130.1 / 128.0 / 173.7 m reported.
- R28: per-head vertical clearance list computed in `selfcheck` (20 heads with a service below, min 762.4 mm; ceiling heads 460 mm rule).
- R29: PDU-top→nearest CHW clearance computed and printed (703.4 mm ×4).
- R30: tray/busway AABBs give a measurable separation (2394.5 mm reported minimum over segment pairs; 394.5 mm at parallel row runs).
- R31: per-service overhead/below-FF lengths computed and printed.
- R32: every segment carries `Pset_DCM_Route.Elevation_mm/StartZ/EndZ` and the band lengths.
- R33: supports not modelled (optional) — max spacing 1500 recorded in `Pset_DCM_Pathway`.
- R34: drops/terminations not modelled (optional).
- R35: `output/reconciliation.json` written next to the IFC.
- R36: reconciliation log captures the 168.3 vs 175.1 mm conflict, A-602 "this schedule governs", A-301/A-602 datum agreement, 1959 vs 1890, 55 vs 555, support spacing and head counts.