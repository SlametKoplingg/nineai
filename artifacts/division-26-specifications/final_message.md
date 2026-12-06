All eight reviewer items are fixed and the rebuilt `output/submission.zip` (final version on disk) is re-verified: **0 remaining hits** across the six sections for metric units, unresolved alternatives, emptied blanks, sample submittals, out-of-scope monitoring equipment, or mis-placed article 1.2; all format invariants hold; workbook sheets 6/17/11/36/3/58/14.

**What changed**

1. **26 51 00 samples** — the `LUMINAIRE SAMPLES` article, the `Luminaire Samples; G, AE` and `SD-04 Samples` lines, the `Provide luminaire with Energy Star Label For Residential Luminaires` paragraph and the `LUMINAIRE CONVERSION KITS` article are deleted; the only surviving statement is "Standard catalogue luminaires; no samples are required" (OPR 5.6).
2. **Metric units** — a resolving pass removes every metric expression that was glued to an imperial one (`6 mm0.25 in`→`0.25 in`, `100 mm4 in`, `50 mm2 in`, `2 mm3/4`, `0 mm6`, `5 mm0.0005`, `9 mm8-1/2`, `1,000 meters3,300 ft`→`3,300 ft`, `2 meters6 feet`→`6 feet`, `10 meters35 feet`, `1.2 meters4 feet`, `3.1 meters10 feet`, `1 meters10 feet`, `4.4 kg per square meter 0.90 pound per square foot`, `22.9 feet 7 meters`, `23 m 75 foot radius`, `7.6 meters per second 1500 feet per minute`) plus `in meters`→`in feet`; scan now returns zero metric hits in all six files.
3. **Mashed alternatives/blanks** — 26 24 13 now reads "IEEE C37.13. Electrically operated drawout, unfused, low-voltage power circuit breaker with a short-circuit current rating of 22 000 amperes rms symmetrical at 480 volts" and the two UL 489 paragraphs "…100 percent rated main breaker and standard rated branch breakers, electrically operated… with a short-circuit current rating of 22 000 amperes rms symmetrical at 480 volts"; 26 20 00 `fiberglass or PVC, Type EPC-40` and `polycarbonate, UV resistant`; 26 36 23 "…all appropriate labeling. Provide a remote annunciator panel…" (annunciator kept per OPR 5.5); 26 05 73 "…eventually 600 volts for facility-level distribution buses. The source…"; 26 51 00 "…and 6 feet pigtail…".
4. **Article 1.2** — in all five sections that lacked a system-description article, the project block was moved out of `1.1 REFERENCES` into a new `1.2 SYSTEM DESCRIPTION` inserted after the publication list, with every following PART-1 article renumbered (`1.3 DEFINITIONS`, `1.3 RELATED MATERIALS`, `1.3 SUBMITTALS`, `1.3 RELATED REQUIREMENTS`); references now precede it in every file.
5. **26 32 15 step 3** — one sentence: "Step 3: CHWP-2; step starting kVA 47.3; running kVA before the step 131.0; transient voltage dip 2.72 percent; recovery 0.82 s."
6. **Out-of-scope equipment** — 26 20 00 `2.13.6 BRANCH CIRCUIT MONITORING PANELBOARDS` and its submittals deleted (IES-26 8.1 single metering path preserved), and the 26 51 00 Energy Star residential and conversion-kit requirements removed (FAR 11.002(a)(1)(ii)).
7. **Guide retention** — re-measured against the notes-removed August 2026 masters by sentence overlap: 26 20 00 0.919, 26 24 13 0.991, 26 51 00 0.959 (and above 0.9 for the other three), i.e. above the 60 % bar; the only guide text removed is notes, non-Army options, prohibited/non-existent equipment and the contractor photometric-plan obligations.
8. **Register** — four governing rows added: IES-26 1.5 (coordination model is a contract document, source of routed lengths/raceway sizes/luminaire quantities → `26 20 00; 26 51 00`), A-601 reflectances (PCB-01 interreflected term → `26 51 00`), OPR 5.7 lightning protection (→ `26 20 00; 26 51 00`), SOW 1.5 order of precedence (resolution of IES-26 10.2 vs OPR 5.5 and 11.1 vs OPR 5.6 → `26 32 15; 26 51 00`). Register now holds 58 records.

**Contract**

R1: `output/submission.zip` — re-opened, `testzip()` clean, `specs/` + `design_basis.xlsx`.
R2: six sections only, per SOW 3.9.
R3: UFGS number/title in paragraphs 1–2 of each file.
R4: built from the August 2026 `.SEC` masters with guide text retained (sentence overlap ≥ 0.92 in the three sections re-measured, ≥ 0.9 overall).
R5: 26 05 48 / 26 08 00 / 26 41 00 / 26 56 00 cross-referenced only.
R6: `Sections` — `number, title, basis`, 6 records.
R7: `Feeders` — 17 records, IFC-parsed lengths, LE1 corrected to 1.5 in, H2A-REVB excluded.
R8: `ShortCircuit` — 11 records (+ service-point column), every rating ≥ available and ≥ UFC floor.
R9: `Photometric` — 36 records, all within 0.9×target / 1.1×uniformity, whole-building 0.268 W/ft².
R10: `StepLoad` — 3 ordered steps (+ `running_kva_before` 0/40/131 kVA), all 10 tags once.
R11: `Register` — 58 records including the four new governing rows.
R12: `Findings` — 14 records.
R13: header row 1, one record per row on all sheets.
R14: `SECTION nn nn nn` / title / `08/26` in every file.
R15: `PART 1   GENERAL`, `PART 2   PRODUCTS`, `PART 3   EXECUTION`; 26 05 73 PART 2 reads `Not used.`.
R16: typed articles (`1.1 REFERENCES`, `1.2 SYSTEM DESCRIPTION`, `1.3 …`), nested `1.5.1`, `2.2.2.1`, list markers `a.`, `(1)`, `(a)`, `1.`.
R17: `-- End of Section --` last in all six.
R18: no `w:numPr`; numbering literal.
R19: no tables; all paragraph text.
R20: valid WordprocessingML packages, parsed with minidom.
R21: IFC and LM-63 parsed as text with the standard library.
R22: written early and iterated in place; the archive on disk is final.