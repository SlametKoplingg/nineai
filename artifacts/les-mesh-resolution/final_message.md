All six points are fixed and verified against the records. The note remains at the same path, 3 pages, nothing new run.

**Deliverable:** `/filesystem/CFDME-2025-041_resolution_note_revA.docx` (preview PDF: `/home/hatch/CFDME-2025-041_resolution_note_revA_preview.pdf`).

**What changed**

1. **The site correction is now built on a record, not an assumption.** §4 cites `Reports/CFDME-2025-041_windload_basis_memo.pdf` §2.1a ("the site's ~750 m ground elevation"), derives ≈92.6 kPa standard atmosphere at that elevation, and gives **D\* ≈ 3.90 m (+3.6 %), index 7.8 / 15.6 / 31.2** at 0.5 / 0.25 / 0.125 m — matching the recomputation. The invented 90–95 kPa assumption is gone entirely, the windload memo is a new row in Table 1 and a full-path entry in the sources, and the false claim is softened to "the met pull and the case-setup record carry neither pressure nor elevation".
2. **One base, one consistent set of numbers.** With the assumption removed there is no range to misapply: the 3.90 m is scaled from the *recorded* 3.76 m (not the recomputed 3.74 m), and the percentage, the value and the three indices all follow from it. Band calls unchanged — in band at 7.8 on the background cell, out on both refined cells.
3. **The production solve log is correctly characterised.** §3 now states that the 0.84 exists only in the fine block of `three_grid_study_outputs.txt`, and that the sole production log is a **steady k-epsilon RAS bring-up on the production mesh** ("Mesh statistics cells 11 214 862", lines 140–141; kEpsilon, line 91) with **no Pope output** — so the 84 % has no production-mesh backing. The self-contradictory "study-grid evidence, not production-mesh evidence" phrasing is removed.
4. **The plume-zone tally is attributed correctly.** §5 defect 3 now credits the checkMesh cellZone lines in `three_grid_study_outputs.txt` for 1,256,640 / 458,080 / 156,800, and says plainly that what is missing is the statement of which edge is representative.
5. **Every source is listed with its complete path from the file-server root** — including the corrected `/Firm/QA/CFDME_QA_Verification_Standard_rev3.pdf` — with no elided "Roots:" prefix.
6. **§1 and §2(a) now say the same thing.** §1 acknowledges the statement of intent on file (the log header phrasing the 0.5 m mesh as sized to target the 5–10 band, and the "plume core" annotation) and narrows the gap to the absent statement that 0.5 m is the representative edge *of the buoyancy-dominated region* as §5.1 defines it; §2(a) makes the identical point when framing the decision.
7. **The two clause quotations are each given to their own section:** §2 says "the representative fire-region cell edge length", and "across the buoyancy-dominated region" is §5.1's wording.

**Contract (updated)**

- **R1:** Word file at the required path; reopens cleanly, 3 rendered pages, no placeholders.
- **R2:** control-row basis statement now claims only record values and labelled computations; §1–§7 confirm nothing new was run.
- **R3:** §1 — result, dx = 0.5 m, D\* = 3.76 m, index 7.52/7.5 in band, with 15.0 and 30.1 and the governing record named.
- **R4:** §2 — either criterion suffices, 84 % meets §5.2; decisions (a) and (b) routed to the Reviewer; D\* noted as already concurred.
- **R5:** §3 — yes physically; mixed metrically; no production-mesh backing and no averaging window.
- **R6:** §4 and Table 1 — four records reconciled, site governs, the 750 m record drives D\* ≈ 3.90 m and index 7.8/15.6/31.2; the prohibited basis (6.5 m, 13.0) identified.
- **R7:** §5 six defects, §6 five actions, §7 disposition table.
- **R8:** §5 defects 1 and 2 — appendix placement and section position, both cited to §3/§6.
- **R9:** §2 — only the 5–10 band and Pope ≥ 80 %.
- **R10:** all eleven documents listed by complete path; every number is a record value or a labelled computation; no GCI.
- **R11:** §1 reconciles D\* 3.74 vs 3.76, index 7.49 vs 7.52, cell counts 11,196,000 vs 11,214,862 and the 0.25/0.125 m question with a named governing record; §4 Table 1 reconciles four ambient/elevation records and quantifies the differences.