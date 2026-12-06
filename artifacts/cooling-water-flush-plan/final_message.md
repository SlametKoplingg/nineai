All eight items are fixed and the package is rebuilt at `output/submission.zip` (7 files, re-verified cross-file).

## What changed

**1 & 2 — one maintenance figure, correct justification.** MOP §2 step 8 now states the turnover top-up carries **MO-500 100 ppm as Mo / PS-330 80 ppm as SiO₂** — the same values as every FINAL_FILL row and every TURNOVER gate threshold. MOP §8 no longer claims Table 5-11's maintenance column (Mo 5–20 ppm) makes RETAIN_AND_TOP_UP illegal: it now records correctly that cl.3.8 **permits** RETAIN_AND_TOP_UP on the residual test (100 ≥ 50, no dilution) but the method is **not adopted**, because the retained molybdate/silicate charge cannot meet the SW-03 Rev B 0.5 mg/L Mo local limit if it is ever drained (VD-06 note 5) — so the charge is drained to the declared HAUL route and the circuit refilled with treated makeup.

**3 — CX-01 TM-1 and TM-3 added** (register now 75 rows): TM-1 "all circuits hydrostatically tested by day 6 (hour 144)" — HYDRO activities finish by hour 8; TM-3 "film formation complete by day 44" — latest PASSIVATE + 240 h hold ends at hour 518.

**4 — CR-022 water rate corrected** to the programme-wide average actually applied, **7.678 USD/1,000 gal** (624,411 gal metered + 76,135 gal trucked, cl.3.10 c), matching `resources.json` and the cost roll-up.

**5 — CR-031 no longer contradicts CR-070**: it now reads "127.5 psig, 120 min; C1/C2/C4/C8 not retested, C3/C5/C6/C7 retested", consistent with the four HYDRO rows.

**6 & 7 — volumes and daily profile reconciled to one number.** V_f and V_s are now rounded to whole gallons at source, so every arithmetic chain closes: `flush_plan` draw = `schedule` Σ`water_draw_gal` = `resources.json` = **700,546 gal**; C4's DRAIN_RINSE = 47,656 = 8 × 5,957. The daily profile is now **recomputed from the schedule rows as written** per SW-01 cl.2 (not from internal objects), so `water_profile.daily` equals the apportionment of `schedule.csv` exactly. Peak day is **project day 7 (hours 168–192), 89,826 gal** — the MOP previously mislabelled it day 22; the daily-water margin is now **0.0236** ((92,000 − 89,826)/92,000), and the MOP's candidate-margin table shows it.

**8 — register ids and consistency.** MOP §4 item 10 now cites **CR-038/CR-039** (the actual UFC ¶6-2.2.3/¶6-2.2.5 rows), not CR-029/CR-030. MOP §5 no longer says the four circuits are "treated as tested for scheduling": it states C3, C5, C6 and C7 are **retested** (HYDRO at hours 0–8) and only C1, C2, C4, C8 are accepted on record — the same thing §2 step 0 and the HYDRO rows say.

## Current package

- **`flush_plan.csv`** (52 rows) — seven stage tokens, HYDRO for C3/C5/C6/C7 only (127.5 psig, 2.0 h, V_f water, HAUL), no placeholders, every pumped row required head < skid head available.
- **`chemistry_plan.csv`** (48 rows) — 50 ppm passivation (Table 5-11), turnover 100 ppm Mo / 80 ppm SiO₂ (paragraph), TTA 10 ppm where copper.
- **`acceptance_matrix.csv`** (80 rows) — TURNOVER thresholds 100 / 80 / 10 ppm and 10³ CFU/mL.
- **`schedule.csv`** (100 activities) — per-displacement water; Σ = 700,546 gal; last activity hour 520; CHEM_CLEAN ≤ 275 h (TM-2 528), film complete ≤ 278 h (TM-3 1056), all ≤ 1128 h (TM-4).
- **`resources.json`** — draw 700,546 gal (624,411 metered / 76,135 trucked, average $7.678/1,000 gal), peak day 89,826 gal, sewer 497,399 gal of 500,000 (2,601 gal headroom), haul 118,638 gal, total **$85,094** (skid 13,560 + crew 31,980 + water 5,379 + sewer 4,676 + tanker 19,931 + chemicals 9,568).
- **`constraint_register.csv`** (75 rows) — TM-1/TM-3 added, rate and hydrostatic values corrected, no superseded/non-adopted document cited.
- **`MOP.md`** — eight `GOVERNING CONSTRAINT` lines (all: authorised programme discharge volume, margin 0.0052), updated water/effluent/cost text, corrected justification, defects and safety section intact.

## Contract
- **R1** seven files in `output/submission.zip`. **R2–R7** all columns present as specified. **R8** MOP narrative + design basis.
- **R9** only the seven stage tokens. **R10** zero placeholders (scripted check). **R11** hired skid ids only. **R12** HYDRO/HOLD unpumped, HYDRO with pressure + duration, HOLD duration only.
- **R13** HYDRO filed only for the four circuits lacking accepted evidence; the other four carry no HYDRO row.
- **R14** every figure recomputed from flows/passes/routes/schedule — the three volume reports now agree to the gallon.
- **R15** turnover method declared (DRAIN_AND_REFILL, with the correct cl.3.8 basis recorded). **R16** MAKEUP/CASCADE_FROM and SEWER/HAUL/NONE only.
- **R17** rejected documents only in MOP §4. **R18** 75-row register including 01 91 13 cl.1.3/1.7/1.9 and CX-01 TM-1…TM-4.
- **R19/R20** five constraints scored per circuit; eight parseable `GOVERNING CONSTRAINT <ckt>: <family> (margin <decimal>)` lines. **R21** ten conflicts, six defects, the CX-02 chart gap. **R22** 29 CFR 1910.1200 safety section. **R23** judgement calls in §8. **R24** exact headers, unordered rows, no roll-ups.