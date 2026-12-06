Fixed and verified.

## The correction

Row 9 of the checklist table (Table 9) previously asserted that the windward probe, "read as Pa", was "a factor of about 1.7 below the 1029 Pa velocity pressure." That was wrong in both directions: 12.4 Pa against 1029 Pa is a factor of **83**, and against 594 Pa a factor of **48** — nearly two orders of magnitude, the opposite of the sentence's conclusion. The 1.7 figure is q_z/p_w = 1029 Pa / 594 Pa = 1.73 (equivalently 21.5 psf / 12.4 psf), a property of the basis memo itself, not a check on the probe.

The row now reads, with each figure independently recomputed:

- **Labelled Pa:** the windward probe at 12.4 Pa sits about **48× below** the 594 Pa design pressure p_w and about **83× below** the 1029 Pa velocity pressure q_z — nearly two orders of magnitude, which is the scale defect Units SOP §4 exists to catch.
- **Read as psf:** it reproduces p_w = **12.4 psf ≈ 594 Pa exactly**, so the labels, not the probe values, are wrong. The defect is a unit-label mismatch.
- The "factor of about 1.7" is identified explicitly as q_z/p_w, a property of the basis memo, "not a check on the probe."
- The side (−9.5 against −10.86 psf ≈ −520 Pa) and leeward (−6.1 against −7.8 psf ≈ −372 Pa) rows **depart from the basis memo even when read as psf** and still require reconciliation under its §4 authority clause.
- Disposition remains **OPEN**, unchanged.

I also swept the whole memo for any comparable ratio or scale statement: the only other such phrase is "a factor of four finer," which is quoted directly from Modeling Standard rev 4 §6. Nothing else in the memo, either CSV, or the README carries the 1.7 claim.

Re-rendered through LibreOffice: 16 pages, table cells intact, row 9 displays cleanly. Nothing outside `output/` was modified.

## Deliverables unchanged in substance

- `output/CFDME-2025-041_validation_memo_20251010.docx` — 16 pages, §1–§15 plus Appendices A–C and §13.1 actions
- `output/CFDME-2025-041_validation_rollup.csv` — 27 rows × 6 columns
- `output/CFDME-2025-041_crossing_derivation.csv` — 11 rows × 7 columns
- `output/README_output.md`

**S = 131 min · D = 118 min · E = +13 min · u_val = ±9 min**; |E| exceeds the 11.8 min criterion by 1.2 min and u_val by 4 min → resolved model error, documented finding only. Largest clearing prediction 129.8 min; largest clearing both tests 127 min. Checklist: item 7 closed, item 6 closable on transcription, items 2, 3, 4, 5, 9 and 10 open.