**`output/submission.zip` rebuilt (112,968 B) with all nine gaps closed and re-verified.**

## What changed

1. **Register R‑08 / R‑38 (and the report appendix) now state the values actually used** — `JOOH 9.5 / HOOH 4.5 / profit 7.9505 / bond 1.1125 / escalation 1.019383 / contingency 5.0 / SIOH 5.7`, with R‑38 showing the weighted‑guidelines arithmetic 20(0.08)+15(0.09)+15(0.0614)+15(0.0848)+5(0.06)+5(0.07)+25(0.0863) = 7.9505 %. `Markups`, every Alternatives formula and the Register now carry one set of numbers.
2. **C03 ampacity** — one circuit per item at the IEDS 2.3 load factor: **345.1 A** (355 × 0.972, ρ = 90 from B‑1/B‑6/B‑7); the same rule gives C01 291.6 A (ρ 120) and C02 277.0 A (ρ 150); C04/C06/C07 330.5 A. Set counts unchanged (C01 3, C02 3, C03 2, others 1).
3. **C06 overhead re‑argued and recommended** — the AREA‑CONGESTED polygon leaves only the 180 ft from SS‑1 (180,480) to (180,300) inside the area, so **OH is admissible** (IEDS 4.1) with that 180 ft built as a concrete‑encased riser duct. C06/OH now $137,991 ($71.79/LF) versus CEDB $443,071, and **OH is the C06 recommendation**; the design has 7 poles (45 ft, riser poles dead‑ended at both ends, 300 ft spans, 1,742 ft of 1/0 ACSR Raven at 196 A at 40 °C, overhead conductor recorded in Items).
4. **Pulls recomputed properly** — tension now accumulates segment by segment with sidewall pressure taken at each 25 ft field bend and at the 36 in riser elbows: **maximum SWBP is 301.4 lb/ft**, well inside the 600 lb/ft of SUB‑33 71 02‑07.
5. **Jam ratio and fill now use the quoted conduit IDs** (Q‑2608‑114 note 6): ductbank pulls **jam 3.79, fill 20.9 %** (EB‑20 5 in ID 5.263); C05 RMC pulls **jam 3.63, fill 22.8 %** (RGS 5 in ID 5.047).
6. **Findings cleaned** — F‑13/F‑14/F‑15 (design iterations) removed from `Findings`; they are now design decisions in the Report §6 and Register R‑62/R‑63/R‑64. 12 genuine GFM findings remain.
7. **F‑04 corrected** — only the 1/0 row duplicates (0.913 at 120 in and 180 in); the 250 kcmil row is 0.972/0.958/0.930/0.915/0.880.
8. **HDD alternatives reproduced from ADD‑26‑311** — one bore per run at the quote's per‑LF for the number of conduits, +15 % deep‑bore surcharge (120 in cover) and $5,400 pits: C01 $106,968, C02 $132,360, C03 $89,304, C04 $101,080, C06 $146,874, C07 $55,448.
9. **R‑21 now states per‑item resistivity and the governing boring** (C01 120/B‑4, C02 150/B‑3, C03 90/B‑1‑B‑6‑B‑7, C04 120/B‑8, C06 120/B‑12‑B‑5‑B‑9, C07 120/B‑8, ambient correction 0.972), and the report §2 carries the same column.

## Verified final state

- Zip root: `conveyance_study.xlsx`, `conveyance_study_report.md`; sheet names and row‑1 headers identical to the template (programmatic check).
- Rows: Items 7, Segments 40, Structures 26, Pulls 27, Alternatives 34, Takeoff 1,577, LaborRates 9, EquipmentRates 10, Markups 9, Register 64, Findings 12; exactly one `recommended` = Y per item; Alternatives K–U and LaborRates G are live formulas.
- Recommendations: C01 CEDB, C02 CEDB, C03 CEDB, C04 CEDB, **C05 RMC**, **C06 OH**, C07 CEDB.
- Markups: JOOH 9.5, HOOH 4.5, profit 7.9505, bond **1.1547** (recomputed on the new recommended‑design base of $2,155,889 → premium $24,169.17 × 1.03), escalation 1.019383, contingency 5.0, SIOH 5.7, ACF 1.0 (with F‑09 quantifying the 16 % effect), WD CA20260022 Mod 5.

## Contract answers

- **R1:** both files at the zip root (re‑opened from the zip).
- **R2:** template sheet names and headers reproduced exactly.
- **R3:** Items — 7 rows, all columns, C06 now carrying `overhead_conductor` "1/0 ACSR (Raven)".
- **R4:** Segments — per item in order from the source, shared vertices, covers 30/58/120 in (blank for OH and C05), duct arrangement, spares, reinforcement, soil, protection, dewatering.
- **R5:** Structures — manholes and, for C06, seven poles (two RISER_POLE dead‑ends, heights, guys); C05 pull boxes.
- **R6:** Pulls — every pull with length, tension, SWBP ≤600, jam ratio and fill on the quoted conduit IDs.
- **R7:** Alternatives — 34 rows, 22 columns, one Y per item.
- **R8:** Takeoff — LUD, quote‑code and SUB lines, all reproducible from the quotes.
- **R9:** LaborRates/EquipmentRates with groups, classifications and sources.
- **R10:** Markups — nine parameters, values as listed.
- **R11:** Register — 64 rows, now including the per‑item resistivity and the design decisions.
- **R12:** Findings — 12 GFM errors only.
- **R13/R14:** Live formula chains, plain references and common functions only.
- **R15:** Specified type/method/code vocabulary.
- **R16:** Every item × every type priced with admissibility and deciding clause.
- **R17:** Each recommendation designed at 10 % level (routes, methods, depths, ducts, structures, cable/sets from governing ampacity, all pulls).
- **R18:** Recommendation = lowest total project cost among permitted types; C06 OH now qualifies and wins.
- **R19:** Report has per‑item recommendation plus labour‑hour, rate and $/LF tables for every type and the design tables of §6.
- **R20:** GFM errors reported with corrections.
- **R21:** Every governing value names its document and revision, and the profit/bond, ACF, superseded‑document and per‑item resistivity reconciliations are stated with the difference quantified.