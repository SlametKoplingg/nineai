All deliverables are written, filed and verified. No IFC model was required by this task (it ships no IFC contract; `check_ifc` therefore has nothing to check), so the whole budget went into the Word package and the case/wiki records it acts on.

## Deliverables

**1. `Municipal_Witness_Test_Package.docx`** — *the* deliverable, 15 sections, 22 tables, ~127 paragraphs.
- Filed: `Document_Store/DER_Program_Office/Municipal_Commissioning/Municipal_Witness_Test_Package.docx`
- Byte-identical copy beside the batch checklists: `Commissioning/Municipal/Municipal_Witness_Test_Package.docx`

**2. Case tracking (system of record), `Document_Store/DER_Program_Office/Case_Tracking/`** — `casetrack.py` (tool), `case_tracking.json` (state), `events.log` (append-only audit), `case_record_CASE-MUNI-2025-06.md`, `determination_CASE-MUNI-2025-06.json`. Case **CASE-MUNI-2025-06**: opened, 2 scheduling items logged (**SI-2025-06-001** Darnwick, **SI-2025-06-002** Holcott), batch determination recorded, reconciliation **MATCH (2 = 2)**, case **closed**.

**3. Commissioning wiki correction**, `Document_Store/DER_Program_Office/Commissioning_Wiki/municipal-batch-2025-06.md` — rev 2 withdraws the batch-level "all sites carry the same disposition" pre-mark for Darnwick and Holcott, records the controlling CEL body rows for all six arrays, links package + case.

## Key results
- **In scope at 07/14/2025:** 6 of 6 arrays (860/640/510/720/980/560 kW; no withdrawal, no PTO of record).
- **Carried on CEL-2025-Q2 (4):** Cravenwood (SM-215K-3P, 11/18/2024), Lockmere (TE-180K, 12/09/2024), Marden Falls (SM-245K-3P, 01/27/2025), Tresbay (VX-140C, 09/16/2024).
- **Not carried (2):** **Darnwick — Arvexa PV-750, never listed on any edition**; **Holcott — Selvix SV-720, listed only on superseded CEL-2024-Q4 and removed at the 04/30/2025 republication** (ENG-PRC-014 §3 cor. 3–5).
- **SOC release list: EMPTY** — no array can be asked of the SOC today. Nearest pair (carried + telemetry closed, awaiting only the Standards Engineering signature): Lockmere and Marden Falls.
- Witness-test package for the 2 not-carried arrays: tests T1–T10 with clause-by-clause basis (ENG-PRC-014 §4.2; DPS-07 Rev 2 §6.2 items 1–7; DIS-01 Rev 4 Table 5-1 Cat. 2), performer = customer/commissioning agent, witness = **S. Rennick** (Halbrook signed both checklists and is conflicted), 12 documentation prerequisites, dates against 08/08/2025 → 08/15/2025 → 09/10/2025.

## Contract
- **R1:** single Word document `Municipal_Witness_Test_Package.docx` — filed and re-opened; python-docx loads 127 paragraphs / 22 tables.
- **R2:** filed in the Program Office municipal commissioning folder: `Document_Store/DER_Program_Office/Municipal_Commissioning/` (copy beside the checklists in `Commissioning/Municipal/`).
- **R3:** witness-test scope and scheduling package for the batch arrays that need one — §7, §8, §9 (Darnwick, Holcott).
- **R4:** SOC release list as at 07/14/2025 — §10: empty, zero arrays, with the conditional nearest-pair statement kept distinct from a release list.
- **R5:** scope determination at 07/14/2025 — §3 (four-condition test; 6 of 6 in scope; queue-record exception EX-02).
- **R6:** carriage determination per in-scope array against CEL-2025-Q2 — §5.1–§5.6.
- **R7:** each determination with its basis from the commissioning records, case tracking and wiki — §5 entries, §2 governing-documents table, §14 source appendix, §11 wiki.
- **R8:** one-way calls made — CARRIED (Cravenwood, Lockmere, Marden Falls, Tresbay) / NOT CARRIED (Darnwick, Holcott) — §1 table and §5 headings.
- **R9:** tests and basis for each not-carried array — §7 table T1–T10 with the governing clause per test.
- **R10:** performer and witness — §8.1, incl. the independence/conflict test.
- **R11:** what must be on file first — §8.2 (P1–P12, ★ items specific to unlisted equipment) and §8.3 sequencing.
- **R12:** waiver disposition reserved to Standards Engineering and not made — §12, restated in the title block and §9.3; verified zero occurrences of "waiver granted"/"is waived".
- **R13:** scheduling item per not-carried array — §9.1 and SI-2025-06-001/-002 in the case (`case_tracking.json`, `events.log`).
- **R14:** batch determination recorded on the case — §9.2 and `determination_CASE-MUNI-2025-06.json`.
- **R15:** case closed after reconciliation of package arrays vs standing items (2 = 2, MATCH) — §9.3, `case_record` §3, `events.log` closure line.
- **R16:** value reconciliation naming every record document per value, governing document and size of difference — §6 (model, nameplate kW, CEL edition/row/effective date, application ID, telemetry, waiver status, per array), with gaps carried to the §13 exception log EX-01…EX-07.