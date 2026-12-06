All seven findings are fixed; the package is rebuilt and re-verified from the zip (four files flat at the root, `testzip()` clean, identical copies at `output/`, `/filesystem/.../output/` and `/app/files/.../output/`).

## Fixes

1. **§6 sidelap arithmetic** — recomputed from the BOM count and the $1.15 rate: 11,720 − 7,032 = 4,688 ea more than three roof-wide = **$5,391**; inside Z2 (1,576 panel lines) 5 vs 3 = **$3,625**, 5 vs 4 = **$1,812** (0.76 % of the package). The old 5,437 and "2,400 $" figures are gone; the paragraph now says the four-per-span option is admissible on shear (Sn 1,293 → 905 plf, G′ 33.8) and why five was kept (731 plf demand on the 36/7 with three, and the 35.0 kip chord against the released 38.0 kip splice).
2. **Bearing (§10.6 / Nordeck §7.4)** — stated as a requirement, not an open item: 1.5 in per sheet required; girders and end supports provide it; the interior 26K9 gives 1.25 in (2.5 in shared); resolution is RFI DC2‑014‑017 for a **3 in top chord** (2 × 1.5 in) or a bearing plate, a hold point on the deck release, with the deck design unchanged. Figures 1.5 in / 1.25 in now appear in the BOM sheet, and both rules are registered (EOR §10.6, Nordeck §7.4, plus the joist schedule N2 bearing width).
3. **Register additions** — LAT §4.2 (half at each wall), §5.3 (tributary-area distribution), §6.4/§7.5 (G′ from the catalogue for the deck selected), §8.1/§8.3 (report shear, deflection, chords, collectors; state wpx, Fpx, classification) and EOR §8.2 (snow and live load not together). Register now **90 rows**.
4. **Over-long rows trimmed** — Table 3‑1 now "106, 130, 177, 222 psf by gage" with a numeric-free `applies_to`; Nordeck §7.1 now "patterns are written 36/n for n = 4, 5, 7 or 9" (5 numeric tokens).
5. **End reaction** — §5 now reports the governing interior-support reaction of the 3-span panel, 1.1 w L = **1,062 lb/ft** < 2,310 lb/ft (Nordeck Table 4‑1).
6. **A_ZONE_FT** — kept at 36 sq ft (the 6 ft × 6 ft check cell) and joined by **A_PLAN_FT = 43,200 sq ft**, the area behind W_SEISMIC_PSF 26.73 and FPX_KIP = 0.1692 × 26.73 × 43,200 = 195.4 kip; §5 explains both keys so neither contradicts the seismic force.
7. **Diaphragm coverage** — the sheet now has nine rows: S05–S08 (envelope), plus explicit `x-torsion` / `y-torsion` rows for S05–S08 (0.75 × pressures at 0.15 × plan dimension; 0.05 × plan dimension for seismic), and S10 with Ω0‑amplified collectors; §4 of the narrative states that each scenario row is the envelope of case 1 and its torsion case.

## Unchanged results (re-verified)

pf 43.66, γ 22.19, hb 1.968, qh 29.93, W_seismic 26.73 psf, Fpx 195.4 kip, wind 118/152 kip; drifts 104.28 / 89.46 / 98.17 / 34.01 psf with bands 41.2–60, 147.54–163.67, 36–53.7, 167.07–179.33; Z1 18 ga 36/9 SCREW‑10/5 (S08 governs, 1038/1226 = 0.847, gravity 146.1 psf), Z2 18 ga 36/7 SCREW‑10/5 (S02 governs, 160.9/177 = 0.909); uplift 94.9/119.8 and 41.0/93.1 psf; 13 rectangles / 2 zones / 1 gage / 2 patterns; BOM 42,192 sf, 17,944 fasteners, 11,720 sidelaps; installed cost **$236,971**; diaphragm SEMI‑RIGID, deflection ≤ 0.80 in vs 11.52 in, chord ≤ 35.0 kip, collector 16.4 kip.

## Contract

- **R1/R2** four files at the zip root; six sheets with exact names and headers (18 DesignBasis rows incl. all 17 required keys; 9 Diaphragm rows; 7 BOM rows).
- **R3–R6** feet on grid 1‑A; one row per rectangle with repeated zone values; verified tiling of 1,172 cells (42,192 sf); `36/9` and `36/7`.
- **R7** all required keys with A_PLAN_FT added to reconcile FPX.
- **R8** four drift rows, PARAPET band now off the inside face at y 179.33.
- **R9** worst demand per zone and the true governing scenario (Z1 S08, Z2 S02).
- **R10** one row per lateral scenario plus the torsion cases.
- **R11** deck area by gage, fasteners, sidelaps (with the bearing figures also recorded).
- **R12/R13** 13 closed zone polylines and labels, framing and openings on their layers (unchanged, still valid AC1015).
- **R14/R15** 90 register rows, current documents only, ≤3 clauses and ≤8 numeric tokens per row, including the newly added lateral-analysis, bearing and combination requirements.
- **R16** the narrative carries every correction and the torsion-case statement.
- **R17/R18** G′ 40.7/45.6 from the selected deck used in the in-plane run; the cost section now defends gage, zones, rectangles and sidelap count against the alternatives.
- **R19** 6×6 ft cell demands, opening-touched cells undocked.
- **R20** all numbers reconciled once and in one place (104.28/160.9, 146.1, 597/0.47, 179.33, 1,062 lb/ft, 5,391/3,625/1,812, 43,200/36).