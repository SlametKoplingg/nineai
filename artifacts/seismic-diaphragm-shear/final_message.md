All eleven items are fixed and the archive is rebuilt.

## Updated summary — `output/submission.zip` (5 files at root, verified)

**Fixes made**
1. **`WEIGHTS` reconciles**: now four one-line rows (S 411.8, N 411.8, W 308.9, E 308.9) which sum with roof 784.0 + RTU 45.0 to **exactly 2,270.4 kip**; the phase-2 RTU 16 kip is labelled "NOT part of W"; `wpx` rows (1,446.8 / 1,652.7) equal roof + RTU + the two relevant *both-line* sums (617.8 / 823.6).
2. **Level vs tributary weight reconciled**: `BASE_SHEAR` states W uses the lever-reduced tributary weight 1,716 plf (SDC-02 §6, FEMA P-2192-V1 §7.6.1 Step 1), notes the gross wall weight 2,604 kip (654.5 ft solid, 840 ft gross) which would give W = 3,433 kip and V = 472 kip, and says why the tributary share governs.
3. **Own inertia added**: `reported.wall_force_kips` is now the **total wall demand** = diaphragm reaction + line own inertia (56.6 kip per S/N line under E-W, 42.5 kip per W/E line under N-S, halved in S11/S12). Envelope: S 162.3, N 171.3, W 165.6, E 169.0 kip; joints ≤ 4.6 kip, tie-downs ≤ 10.2 kip, collectors scale accordingly.
4. **One cost figure: 333,078 USD** in `design_record.json`, `constraint_register.xlsx` (itemised) and `design_basis.md` §8 (deck 80,996 + chord/collector 30,012 + joints 20,020 + base 42,120 + anchors 10,080 + premium 149,850 ≤ 395,000).
5. **C2 governs for all eight DR lines** in `collector_lines`, `CHORD_FORCES` (213.8 kip), the DXF labels and `design_basis.md` §7 (ratios 0.76–0.80).
6. **Per-direction wall forces in the DXF**: E-W view S 162.3 / N 171.3 / W 42.0 / E 45.3 kip; N-S view S 53.1 / N 53.2 / W 165.6 / E 169.0 kip.
7. **PCS-014 row corrected**: 81 panels and 31 ft height used; panel widths are *not* used as geometry (erected positions from ERL-2026-08, RFI-041, CDDC-SV-2026-041).
8. **Drag strut continuity stated**: DR-S1/S2 and DR-N1/N2 erected as one continuous C2 run spliced at X = 120 ft (inside D-4), DR-W1/W2 at Y = 90 ft (inside EY-1); new register row, `conflicts_resolved` key and DXF note.
9. **Deflection working added** to `DIAPHRAGM_FORCES` (span, depth, w_px, semi-rigid δ, wall drift, Cdδ/Ie, limit) with the shear-beam check; the 240 ft span belongs to N-S loading (W↔E walls), giving 2.91 in N-S vs 1.49 in E-W.
10. **PC-101/PC-301 register row removed**; a new row cites A-101 Rev 3 only for opening head heights (spandrel solid fractions).
11. **DXF `$EXTMIN`/`$EXTMAX` set to (−90,−90)–(620,230)**; `design_basis.md` §3 now tabulates all 13 conflicts (SDC, Building A record and design format added).

Register now has 68 rows; JSON has 15 resolved conflicts; all seven DXF layers and six calc sheets intact.