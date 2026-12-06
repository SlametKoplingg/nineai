# CFDME-2025-041 — Validation memo deliverable set (issued 10/10/2025)

## What is here

| File | What it is |
|---|---|
| `CFDME-2025-041_validation_memo_20251010.docx` | **The deliverable.** Word memo supplying §7 of the Phase 1 report rev C: assembly/certification determination, governing criterion and crossing times, experimental value and disposition on the client figure, the S/D/E/u_val rollup, the error against the acceptance criterion and against the validation uncertainty, the two diagnostic comparisons, the largest passing prediction, the wildfire-scope statement, the rating/authority question, the stamp language, the peer-review checklist disposition, the Phase 1 consequences, a sendable paragraph for Bianca Rennert, and appendices A–C (rollup table, crossing derivations, paste-ready report §7 text). |
| `CFDME-2025-041_validation_rollup.csv` | Machine-checkable form of every number in the memo, with unit, source document, source locator and note. One row per quantity. |
| `CFDME-2025-041_crossing_derivation.csv` | The bracketing samples and the interpolated crossings behind 131 min and 176 min, so a reviewer can confirm the times without opening the companion results file. |
| `README_output.md` | This file. |

## The four numbers

**S = 131 min · D = 118 min · E = +13 min · u_val = ±9 min**

- S: crossing of the 181 °C rise on `T_unexposed_max_C` in `Projects/CFDME-2025-041_Ocotillo_WUI/Validation/E119_companion_sim_results.csv` (130.94 min, reported 131 min).
- D: Red Butte report RBFMT-25-0918 §5.2/§5.3 — single-point criterion at TC-6, 118 min (average criterion 163 min; single-point governs).
- Acceptance criterion 0.10 × D = 11.8 min → **|E| = 13 min exceeds it by 1.2 min**; |E| = 13 min exceeds u_val = ±9 min by 4 min → resolved model error, documented finding only, no validation claim.
- Largest prediction that would have cleared the criterion: **129.8 min** (129 min as a whole minute). Largest that clears both tests: **127 min**. Any prediction at or below 127 min clears both; a prediction between 127 min and 129.8 min clears the 10 % criterion but exceeds u_val and must still be released as a documented finding.

## Two verification deficiencies recorded, not fixed

1. **Traceability of S.** The companion results file carries no run identifier, and the only solver log on file (`Case/logs/log.solve_20251009_attempt3.txt`) is a steady SIMPLE bring-up run that cannot produce a 180-minute transient thermal history.
2. **Cross-regime case.** `Case/system_archive/OAS_case_setup_from_DWA.txt` is the Dry Wash Aerospace high-altitude aerodynamics case carried forward (rhoSimpleFoam, steady RANS, non-reacting, radiation off, 0.4 kg/m³, 223 K, M 0.25, adiabatic walls, no conjugate regions), contrary to Modeling Standard rev 4 §7; the live `Case/system/controlDict` violates the mandatory §4 time-stepping entries.

Neither deficiency is an invitation to change D. D stays at 118 min (Validation Procedure rev 2 §6).

## Sources consulted

- `Firm/QA/CFDME_Validation_Procedure_rev2.pdf` (§3–§7, §9)
- `Firm/QA/CFDME_QA_Verification_Standard_rev3.pdf`
- `Firm/QA/Reviews/CFDME-2025-041_peer_review_checklist.docx`
- `Firm/Standards/CFDME_Modeling_Standards_Fire_rev4.pdf` (§3, §4, §6, §7, Appendix A)
- `Firm/Standards/CFDME_Standards_Digest_rev1.pdf` (§4, ASTM E119 vs WUI)
- `Firm/Standards/CFDME_Units_SOP_rev2.pdf`
- `Firm/Standards/Reference_Cases/fireFoam_transient_controlDict.txt`
- `Projects/CFDME-2025-041_Ocotillo_WUI/Validation/RedButte_E119_test_report_20250924.pdf` (RBFMT-25-0918)
- `Projects/CFDME-2025-041_Ocotillo_WUI/Validation/Ironwood_certification_memo_20250929.pdf` (IWFPE-CERT-25-0374)
- `Projects/CFDME-2025-041_Ocotillo_WUI/Validation/E119_companion_sim_results.csv`
- `Projects/CFDME-2025-041_Ocotillo_WUI/Validation/burn_data_original_vs_revised.csv` (client figure — recorded, not adopted)
- `Projects/CFDME-2025-041_Ocotillo_WUI/Correspondence/20251009_Rennert_revised_burn_data.eml`
- `Projects/CFDME-2025-041_Ocotillo_WUI/Correspondence/20251009_Buckhalter_geometry_revD.eml`
- `Projects/CFDME-2025-041_Ocotillo_WUI/Geometry/OAS-WUI-01_revC.FCStd`, `OAS-WUI-01_revD.FCStd`, `OAS_wall_assembly_section.png`
- `Projects/CFDME-2025-041_Ocotillo_WUI/Case/logs/log.snappyHexMesh_20251009.txt`, `log.solve_20251009_attempt3.txt`
- `Projects/CFDME-2025-041_Ocotillo_WUI/Case/system/controlDict`, `Case/system_archive/OAS_case_setup_from_DWA.txt`, `Case/verification/three_grid_study_outputs.txt`
- `Projects/CFDME-2025-041_Ocotillo_WUI/Reports/CFDME-2025-041_Phase1_report_revB.docx`, `..._scoping_memo_20251008.docx`
- `Projects/CFDME-2025-041_Ocotillo_WUI/Contracts/CFDME-2025-041_SOW_signed_20251008.pdf`, `..._change_order_log.xlsx`
- `Projects/CFDME-2025-041_Ocotillo_WUI/Ops/CFDME-2025-041_budget_tracker.xlsx`, `Deliverables/..._deliverable_manifest.xlsx`

No file outside `output/` was created or modified.
