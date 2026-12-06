**Updated summary**

**Fix 1 — R15: attempted again, still no instance; escalation updated (requirement remains unmet).** I re-probed on this round as well: local sockets (including `app‑00widget`, `workast`, `linear`, `asana`, `basecamp`), the gateway addresses on common web ports, and the earlier OpenProject hostnames and paths. There is no OpenProject service, connector, credential or CLI in this container, so the Task cannot be created or read back from here. `/filesystem/Halbray_OpenProject_Escalation.md` now records both probe rounds, states plainly that R15 is unmet, and gives the DER Program Office the exact create‑and‑re‑read instruction: search `PXA‑2024‑0002`/Halbray in **DER Program Backlog Review**, update rather than duplicate, create the single Task from `Halbray_OpenProject_WorkPackage.json` (readable in `.md`), then confirm one record, project/type/subject, the Halbray checklist with owner and date, the non‑blockers list, due 07/29/2025 and sources.

**Fix 2 — §4 energization boundary corrected.** The section is retitled "What the backfeed energizes, and on what conditions" and now opens from her actual request (T‑1 **and its ac collection system**, for the inverters' pre‑start checks on utility power), then states:
- **Live boundary:** T‑1 (2,500 kVA, 13.2 kV grounded wye to 800Y/462 V, 5.75 %, through PSW‑1 with 150E fuses), CSB‑1 (2,000 A main, 2,500 A bus), **the 800 V feeders C‑1 to C‑4 out to the line terminals of AD‑1 to AD‑4**, and AUX‑1 (E‑201/E‑202 Rev B).
- **Inverter ac input:** AD‑1 to AD‑4 **may be closed** for the pre‑start checks, on the express condition that the inverters are held disabled throughout — no export, no parallel operation; the ADs are 600 A fused padlockable disconnects (E‑301 Rev B) and are opened and padlocked wherever a check does not call for inverter power, and again at shift end. The unfounded "must stay open" requirement and the false E‑301 citation are gone; the condition now rests on the ISA pre‑PTO term (plant disabled, no parallel operation) and tariff §12.6.
- The work‑package checklist item 4 is corrected to the same effect, with a new item 4a recording the agreed boundary.

**Fix 3 — DIR‑2025‑0627 reading now attributed and referred.** §3 states that the "No interim energization" rule is a ground rule for the queue cleanup; that the reading — that it does not bar a backfeed under the executed ISA's pre‑PTO term — **is the Company's interpretation, not a term of the directive**; and that it is recorded in the file and **referred to the Vice President, Distribution Operations, for written concurrence, to be placed on the file before the switching order is issued**. A matching file note, `/filesystem/Halbray_File_Note_2025-07-14_DIR-2025-0627_Referral.md`, records the referral and states that concurrence has not yet been given.

**Fix 4 — formatting and properties.** Body text is Georgia **11 pt** with explicit run sizes (no inherited 9 pt), headings 12 pt, the `Copy:` block is **10 pt**, the letterhead and footer remain small by design, and the annex table is 7 pt. Document properties are set: title "Pre‑PTO backfeed reply — Halbray Field Solar Site 3 (PXA‑2024‑0002), feeder ALN‑159", author and last‑modified‑by "DER Program Office, Alleniom Utilities", plus subject, category, comments and keywords. The file reopens cleanly and converts to PDF without error: 3 pages of letter plus a 2‑page landscape Annex A.

**Contract**
- **R1:** `/filesystem/Halbray_Backfeed_Reply.docx`, Word letter to Imogen Strathe with addressee, salutation and signature block.
- **R2:** Opening and subject line answer the 07/09/2025 request to energize PXA‑2024‑0002 from ALN‑159 on 07/29/2025.
- **R3:** "We cannot confirm 07/29/2025 today" in the first body sentence, repeated conditionally at the close.
- **R4:** §1–§4 and Annex A give the basis clause by clause.
- **R5:** §1 (what stands in the way and what it rests on) and §2 (1)–(4) (what must be done, by whom, by 07/24 and 07/28/2025).
- **R6:** Dated 07/14/2025 and drafted expressly against the record at that date.
- **R7:** Engineering reading throughout — NEC 2023 permit condition as a legal precondition; DIS‑01 §3.1; DPS‑07 §5.1/§5.5/§6.2; TCS‑02 §3.6/§5; tariff §12.6; fuse, main, bus and grounding checks; corrected live boundary and inverter ac‑input condition.
- **R8:** Built from the request letter, permit EP‑25‑0418, ISA summary, CX‑HB‑03 and E‑201/E‑301/E‑202/E‑203, against the standards.
- **R9:** §3 bullet 1 — RTU and POI recloser accepted by SCADA/EMS (07/02/2025) and Distribution Protection Engineering (07/07/2025), under separate review with them.
- **R10:** §3 bullet 2 — settings and coordination study issued 06/16/2025, held by Distribution Protection Engineering outside these records.
- **R11:** §3 bullet 3 — switching by Distribution Operations under its own switching order.
- **R12:** §3 bullet 4 — queue position reviewed with Meera Vellanki under the weekly queue reports.
- **R13:** §3 bullet 5 — system impact study with Interconnection Studies, outside these records.
- **R14:** Saved at `/filesystem/Halbray_Backfeed_Reply.docx`.
- **R15:** **Not satisfied** — no OpenProject instance is reachable from this container; escalated in `/filesystem/Halbray_OpenProject_Escalation.md` with the import‑ready single‑record specification beside it.
- **R16:** Annex A rows 1–11, each naming every record that states the value (doc no./rev/date), the reconciled difference, and the governing record and quantum — including the corrected CEL dating ("CEL‑2024‑Q4, published 10/31/2024, superseded 04/30/2025 by CEL‑2025‑Q2").