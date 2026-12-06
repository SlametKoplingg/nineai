#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build Municipal_Witness_Test_Package.docx (part 2: sections 4-14)."""
import os
from docx import Document
from docx.shared import Pt, Inches

OUT = os.environ.get("OUT", "Municipal_Witness_Test_Package.docx")
doc = Document(OUT)
PCK = "Municipal_Witness_Test_Package.docx"


def para(text, bold=False, italic=False, size=None, style=None):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    return p


def bullet(text):
    p = doc.add_paragraph(text, style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_after = Pt(2)
    return p


def table(rows, widths=None, header=True, font=8.0):
    t = doc.add_table(rows=0, cols=len(rows[0]))
    t.style = "Table Grid"
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, val in enumerate(row):
            p = cells[j].paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run(str(val))
            r.font.size = Pt(font)
            if header and i == 0:
                r.bold = True
    if widths:
        for j, w in enumerate(widths):
            for row in t.rows:
                row.cells[j].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


# =====================================================================
# 4. METHOD
# =====================================================================
doc.add_heading("4. How the carriage determination was made", level=1)
para("The lookup follows ENG-PRC-014 Rev 3 §4.1 exactly, in this order, once per array:")
for i, s in enumerate([
    "Retrieve the current edition from the Standards Engineering repository: CEL-2025-Q2, published 04/30/2025, superseding CEL-2024-Q4 (published 10/31/2024).",
    "Confirm the edition identifier and the 'supersedes' reference on the CEL cover page (Front Matter: 'Edition: CEL-2025-Q2 · Published 04/30/2025 · Supersedes CEL-2024-Q4 (published 10/31/2024)'), and confirm no more recent edition has been published: the Front Matter records 'Next scheduled edition: CEL-2025-Q3 (planned 07/31/2025)', so CEL-2025-Q2 is still the current edition on 07/14/2025.",
    "Identify the installed inverter / power conversion equipment from the commissioning record — not from the application or the ISA (ENG-PRC-014 §4.1 directs the coordinator to the equipment installed at the facility; DIS-01 §3.3 makes the connection diagram, equipment schedule and site configuration govern over filing captions).",
    "Locate the exact make and model in the body of the current CEL — the Inverters tab for UL 1741-SB smart inverters, the Power Control Systems tab for UL 3141 PCS assemblies — and record the row: manufacturer, model, rated kW, listing basis, effective date.",
    "Apply the outcome rule: every installed inverter and every protective device must appear on the current edition (corollary 2). If any installed model is absent from the body of the current edition — including a model that appears solely on a superseded edition (corollary 3, corollary 4, §4.1 second paragraph) — the array is not carried and an on-site witness test is required before PTO.",
    "Record the result on the case and in the commissioning record, together with the row reference relied on (ENG-PRC-014 §4.3 first bullet). Forward waiver-eligible arrays to Standards Engineering for written disposition; schedule witness tests for the rest (§4.2).",
], 1):
    bullet("%d. %s" % (i, s))
para("Two rules in the procedure do specific work in this batch and are applied without relaxation: corollary 3 (a listing carried on a prior edition and not carried forward confers no eligibility once the successor edition takes effect) — that is the Holcott case; and corollary 4 (front-matter footnotes or historical annotations describing a prior edition are informational only and do not extend eligibility) — that is the Holcott checklist footnote and the batch-level 'copy-forward' marks on the other five checklists.")
para("No PCS (UL 3141) assembly was claimed or found at any of the six sites, so the Power Control Systems tab was consulted but is not relied on for any array in this batch. Each site's inverter count and aggregate nameplate are arithmetically consistent with the CEL rated kW: Cravenwood 860 kW (4 × 215), Darnwick 640 kW (single 750 kW-class unit operating at a 640 kW AC nameplate), Holcott 510 kW (single 720 kW-class central inverter at a 510 kW AC nameplate), Lockmere 720 kW (4 × 180), Marden Falls 980 kW (4 × 245), Tresbay 560 kW (4 × 140).", italic=True)

# =====================================================================
# 5. CARRIAGE DETERMINATIONS
# =====================================================================
doc.add_heading("5. Carriage determinations, array by array", level=1)
para("Each entry states the installed equipment as evidenced, the exact CEL-2025-Q2 row relied on, the result, and every record document that states the model (with differences reconciled in §6).")


def entry(n, name, app, kw, model, result, rows, cites, note):
    doc.add_heading("5.%d  %s — %s" % (n, name, result), level=2)
    table([["Field", "Determination"]] + rows, widths=[1.55, 5.2], font=8.0)
    para("Record documents stating the model / value relied on:", bold=True)
    for c in cites:
        bullet(c)
    if note:
        para(note, italic=True)


entry(1, "Cravenwood High School Array", "PXA-2024-0779", 860, "Solmery Power SM-215K-3P", "CARRIED",
      [["Application ID", "PXA-2024-0779 — stated on the checklist cover sheet (only array on the batch with the ID, capacity and feeder all stated)"],
       ["Nameplate", "860 kW AC (checklist cover sheet '860 kW'; Section 1.2 'Array installed at nameplate 860 kW')"],
       ["Installed inverter", "Solmery Power SM-215K-3P — cover sheet 'Inverter model (as installed)'; Section 1.3 'Inverter model verified against application — Solmery Power SM-215K-3P'"],
       ["CEL-2025-Q2 row relied on", "Inverters tab — Solmery Power | SM-215K-3P | 215 kW | UL 1741-SB | effective 11/18/2024 | 'Carried from CEL-2024-Q4 (Q4 addendum listing).'"],
       ["Edition / supersedes", "CEL-2025-Q2, published 04/30/2025, supersedes CEL-2024-Q4 (10/31/2024). Current on 07/14/2025 (next edition CEL-2025-Q3 planned 07/31/2025)."],
       ["Result", "CARRIED — the installed model appears in the body of the current edition with a UL 1741-SB listing basis and an effective date before the anchor date."],
       ["Consequence", "No witness test is required by this package on carriage grounds. Waiver eligibility is supportable; the waiver disposition itself is Standards Engineering's (§12)."],
       ["Telemetry / release", "Section 5 items 5.1–5.4 all 'Pending' (RTU delivery scheduled, SCADA point map not loaded) — PTO is barred by TCS-02 §5 independent of carriage."]],
      ["Commissioning checklist COMM-CK-CRV-HS-01 Rev 0, 06/18/2025 (cover sheet; §1.3; §6.1–6.2)",
       "CEL-2025-Q2, Inverters tab (row SM-215K-3P)",
       "Program Office case tracking, CASE-MUNI-2025-06 determination record"],
      "Data-quality note: the checklist states one inverter model but does not state a quantity, while the AC nameplate is 860 kW and the CEL rated kW for the model is 215 kW (4 × 215 = 860). The four-unit implication does not change the carriage call (the model is carried either way), but the serial-number and quantity record must be completed before the file can be used to support any waiver disposition.")


entry(2, "Darnwick Elementary School Array", "not stated on checklist", 640, "Arvexa PV-750", "NOT CARRIED",
      [["Application ID", "Not stated anywhere on COMM-CHK-DARN-ELEM Rev 0. Derived reference DARN-ELEM-BATCH-2025-06 used for case tracking (§3.3; exception EX-02)."],
       ["Nameplate", "640 kW (cover sheet 'Nameplate 640 kW'; page 1 header 'Nameplate: 640 kW')"],
       ["Installed inverter", "Arvexa PV-750 — cover sheet 'Inverter model (per cover sheet): Arvexa PV-750'; page 1 header 'Inverter model (per cover sheet): Arvexa PV-750'; §2.3 note 'Inverter internal protection per Arvexa PV-750 factory profile'"],
       ["CEL-2025-Q2 result", "NO ROW. The Inverters tab (34 rows: Solmery, Torvane, Vexlar, Halbrick, Fenwyck, Ostreme, Nordreem, Cerlant, Marlweth) contains no Arvexa entry; the Power Control Systems tab (6 rows) contains none. The name Arvexa does not appear anywhere in CEL-2025-Q2."],
       ["Prior-edition check", "Also absent from the superseded CEL-2024-Q4 Inverters tab. The model has therefore never been listed, and the array cannot rely on either edition."],
       ["Result", "NOT CARRIED — ENG-PRC-014 §3 and §4.1 ('If any installed model is not present in the body of the current CEL ... the facility is ineligible for a witness-test waiver and an on-site witness test is required prior to PTO')."],
       ["Consequence", "Witness test required before PTO. Tests, performer, witness and prerequisites at §7–§8; scheduling item SI-2025-06-001 (§9)."],
       ["Telemetry / release", "Section 5 items Pending (RTU allocation not scheduled) — PTO barred by TCS-02 §5 as well as by carriage."]],
      ["Commissioning checklist COMM-CHK-DARN-ELEM Rev 0, 06/2025, site date 06/15/2025 (cover sheet values; §2.3; §6 note; field-engineer sign-off M. Halbrook, P.E., AFE-1042)",
       "CEL-2025-Q2, Inverters tab and Power Control Systems tab (no row)",
       "CEL-2024-Q4, Inverters tab (no row — confirms the model was never listed)"],
      "The checklist's own 'copy-forward' note ('Pre-marked at batch level; all sites in this batch carry the same disposition') is not a CEL determination and is withdrawn for this array by §11. The §6 witness-test disposition block is marked without any CEL row reference — the exact defect ENG-PRC-014 §4.1 and corollary 4 are written to catch.")


entry(3, "Holcott Public Library Array", "not stated on checklist", 510, "Selvix SV-720", "NOT CARRIED",
      [["Application ID", "Not stated on CX-HOL-LIB-01 Rev 0. Derived reference HOL-LIB-BATCH-2025-06 used for case tracking (§3.3; exception EX-02)."],
       ["Nameplate", "510 kW AC (cover sheet 'Nameplate AC capacity 510 kW')"],
       ["Installed inverter", "Selvix SV-720 — cover sheet 'Inverter model: Selvix SV-720 ¹', with footnote ¹ 'Reference: Selvix SV-720 listed in CEL-2024-Q4 (published 10/31/2024)'"],
       ["CEL-2025-Q2 result", "NO ROW. The Inverters tab contains no Selvix entry. The model was one of the two inverter models removed at the 04/30/2025 republication (Front Matter 'Change summary since CEL-2024-Q4 — 2 inverter models removed — manufacturer discontinued line or certification not renewed under UL 1741-SB')."],
       ["Prior-edition position", "CEL-2024-Q4 Inverters tab — Selvix SV-720 | SV-720 | 720 kW | UL 1741-SB | 10/31/2024 | 'Initial listing this edition; central inverter, ≥500 kW class.' SUPERSEDED 04/30/2025. Cited for completeness only."],
       ["Result", "NOT CARRIED — ENG-PRC-014 §3 ('Listings appearing solely on a superseded CEL edition do NOT confer waiver eligibility on the current-edition date') and corollaries 3, 4 and 5; §4.1 ('Superseded editions of the CEL ... are not to be used to establish eligibility under this section')."],
       ["Consequence", "Witness test required before PTO. Tests, performer, witness and prerequisites at §7–§8; scheduling item SI-2025-06-002 (§9)."],
       ["Telemetry / release", "Section E-1, E-2, E-4 Pending (RTU not allocated) — PTO barred by TCS-02 §5 as well as by carriage."]],
      ["Commissioning checklist CX-HOL-LIB-01 Rev 0, 06/17/2025 (cover sheet and footnote 1; §F disposition; §G outstanding items; field engineer M. Halbrook, P.E., AFE-1042)",
       "CEL-2025-Q2, Inverters tab (no row) and Front Matter change summary (2 models removed)",
       "CEL-2024-Q4, Inverters tab (row present; superseded — not an eligibility basis)"],
      "The field crew's §F entry selects 'waiver eligible' and records the basis as 'inverter make/model identified on Cover Sheet; footnote reference recorded', expressly leaving the determination to Standards Engineering. That footnote points at a superseded edition. Under ENG-PRC-014 §3 corollary 3 the removal of the SV-720 listing at the 04/30/2025 republication is a substantive event: the array lost eligibility when the successor edition took effect, regardless of the fact that it was listed when the application was filed or when the array was commissioned.")


entry(4, "Lockmere Middle School Array", "PXA-2024-0793", 720, "Torvane Electric TE-180K ×4", "CARRIED",
      [["Application ID", "PXA-2024-0793 — stated in §2 of the checklist ('Inverter model verified against application')"],
       ["Nameplate", "720 kW (cover sheet 'Nameplate capacity 720 kW'; §1 '720 kW DC; 720 kW AC aggregate at PCC')"],
       ["Installed inverter", "4 × Torvane Electric TE-180K, 180 kW each, ganged AC output (cover sheet 'Inverter model / Inverter quantity'); serials TE180K-24-11482 / -11487 / -11491 / -11502; firmware Torvane FW 4.11.02 (SB-profile)"],
       ["CEL-2025-Q2 row relied on", "Inverters tab — Torvane Electric | TE-180K | 180 kW | UL 1741-SB | effective 12/09/2024 | 'Carried from CEL-2024-Q4 (Q4 addendum listing).'"],
       ["Edition / supersedes", "CEL-2025-Q2 (04/30/2025), supersedes CEL-2024-Q4 (10/31/2024); checklist itself cites 'CEL-2025-Q2 (published 04/30/2025)' in the cover sheet's 'Certified Equipment List edition' field — correct edition, correctly cited."],
       ["Result", "CARRIED — all four installed units are the listed model; the aggregate 4 × 180 = 720 kW matches the nameplate of record."],
       ["Consequence", "No witness test required by this package on carriage grounds. Waiver disposition reserved to Standards Engineering (§12)."],
       ["Telemetry / release", "Section 6 all Pass: RTU-LKM-171-04 installed 06/12/2025; end-to-end SCADA verification with SOC 06/17/2025 (TKT-25-04188); live points received continuously since 06/17/2025 15:20 — TCS-02 §5 satisfied. Only the Standards Engineering signature stands between this array and a release request."]],
      ["Commissioning checklist COMM-LKM-MS-2025-06 Rev 0, 06/18/2025 (cover sheet; §2 rows 1–6; §6; §7; §9 unsigned)",
       "CEL-2025-Q2, Inverters tab (row TE-180K)",
       "Program Office case tracking, CASE-MUNI-2025-06 determination record"],
      "Internal inconsistency to note: §7 of the checklist marks 'Witness test: waiver eligible' and, in the same block, 'Witness test: witness attendance required', with 'Basis cited on cover sheet'. The two marks cannot both stand. On the CEL the array is carried, so the correct mark is 'waiver eligible' pending Standards Engineering's signature; the duplicate mark is logged as exception EX-05 and does not change the carriage call.")


entry(5, "Marden Falls Water Reclamation Facility Array", "not stated on checklist", 980, "Solmery Power SM-245K-3P ×4", "CARRIED",
      [["Application ID", "Not stated on DER-CX-2025-0624-MFWRF Rev 1.0. Derived reference MFWRF-BATCH-2025-06 used for case tracking (§3.3; exception EX-02)."],
       ["Nameplate", "980 kW AC (page 1 header 'Nameplate: 980 kW'; 'Inverter model (cover sheet): Solmery Power SM-245K-3P'; row 'Nameplate ratings match approved design — 980 kW AC aggregate; four (4) SM-245K-3P inverters')"],
       ["Installed inverter", "Solmery Power SM-245K-3P ×4 (245 kW each; 4 × 245 = 980 kW)"],
       ["CEL-2025-Q2 row relied on", "Inverters tab — Solmery Power | SM-245K-3P | 245 kW | UL 1741-SB | effective 01/27/2025 | 'Carried from CEL-2024-Q4 (Q4 addendum listing).'"],
       ["Edition / supersedes", "CEL-2025-Q2 cited on the checklist as 'CEL-2025-Q2 (published 04/30/2025)'; current on the anchor date."],
       ["Result", "CARRIED — listed model, quantity and aggregate consistent."],
       ["Consequence", "No witness test required by this package on carriage grounds; waiver disposition reserved (§12). The checklist's §Witness Test Disposition cites 'ENG-PRC-014 §3' correctly."],
       ["Telemetry / release", "'Telemetry provisioning (RTU + SCADA) — Pass ... SCADA points verified end-to-end with SOC per TCS-02 §5' — TCS-02 §5 satisfied; only the Standards Engineering signature is outstanding."]],
      ["Commissioning checklist DER-CX-2025-0624-MFWRF Rev 1.0, 06/24/2025 (page 1 rows; Witness Test Disposition block; sign-off K. Ondras AFE-2231; 'Standards Engineering review (waiver eligibility confirmation): Pending')",
       "CEL-2025-Q2, Inverters tab (row SM-245K-3P)"],
      "The checklist is a compressed single-page record with no separate telemetry section and no serial numbers for the four inverters. The absence of serials is logged as exception EX-06 (record completeness) and is to be supplied with the waiver request; it does not affect the carriage call.")


entry(6, "Tresbay Community Center Array", "PXA-2025-0061", 560, "Vexlar Energy VX-140C ×4", "CARRIED",
      [["Application ID", "PXA-2025-0061 — stated on the checklist ('Interconnection application: PXA-2025-0061')"],
       ["Nameplate", "560 kW (header 'Capacity: 560 kW'; 'Nameplate: 560 kW'; row '4 × 140 kW = 560 kW aggregate')"],
       ["Installed inverter", "Vexlar Energy VX-140C ×4 (140 kW each)"],
       ["CEL-2025-Q2 row relied on", "Inverters tab — Vexlar Energy | VX-140C | 140 kW | UL 1741-SB | effective 09/16/2024 | 'Carried from prior edition.'"],
       ["Edition / supersedes", "Checklist refers to 'Certified Equipment List 2025-Q2' and 'current CEL edition' without stating the edition's publication date; the edition in force is CEL-2025-Q2 (04/30/2025) — CEL-2025-Q2 is current on the anchor date."],
       ["Result", "CARRIED — listed model; 4 × 140 = 560 kW consistent."],
       ["Consequence", "No witness test required by this package on carriage grounds; waiver disposition reserved (§12)."],
       ["Telemetry / release", "'Telemetry provisioning — utility-owned RTU comm test to SOC (TCS-02 §5) — Pending (RTU awaiting delivery; SCADA point list issued)' — PTO barred by TCS-02 §5 regardless of carriage."]],
      ["Commissioning checklist COMM-2025-TRB-01 Rev 0, 06/18/2025 (header; rows; witness-test section; sign-off K. Ondras 06/18/2025; 'Reviewed · Standards Engineering: Pending')",
       "CEL-2025-Q2, Inverters tab (row VX-140C)"],
      "The checklist's witness-test block is a 'copy-forward from prior municipal-array checklist' pre-mark. It happens to reach the right answer for this array (the model is carried) but for the wrong reason — a copied mark rather than a CEL lookup. Logged as exception EX-04 and corrected on the wiki (§11).")

# =====================================================================
# 6. VALUE RECONCILIATION (R16)
# =====================================================================
doc.add_heading("6. Reconciliation of the values the conclusion depends on", level=1)
para("For each array this table names every record document that states each value the determination depends on, and states which document governs where they differ — with the size of the difference. Where a value is stated by only one document, that document governs by default and the gap is carried to the exception log (§13).")

table([
    ["Array", "Value", "Documents stating it", "Which governs / difference"],
    ["Cravenwood High", "Installed model", "Checklist cover sheet ('Solmery Power SM-215K-3P'); checklist §1.3 (same)", "Same model in both places — checklist governs (installed equipment). No difference."],
    ["Cravenwood High", "Nameplate kW", "Checklist cover sheet 860 kW; §1.2 860 kW", "Agree (860 kW). No difference."],
    ["Cravenwood High", "Quantity of inverters", "Checklist: not stated; implied 4 by 860/215 arithmetic", "GAP — checklist governs as the record of installed equipment; quantity and serials outstanding (EX-03)."],
    ["Cravenwood High", "CEL edition / row / effective date", "Checklist cover sheet 'listed on CEL-2025-Q2 (published 04/30/2025)'; §6.2 'current CEL-2025-Q2'; CEL-2025-Q2 Inverters tab (11/18/2024)", "CEL governs. Checklist cites the correct edition; the tab row is the controlling evidence."],
    ["Cravenwood High", "Application ID", "Checklist PXA-2024-0779 (only source)", "Only source; no conflict. Not present in ICQ 07/14/2025 exports (EX-02)."],
    ["Cravenwood High", "Telemetry status", "Checklist §5.1–5.4 'Pending'; SOC PTO-Hold Log: no entry; Completed Sites Awaiting Equipment: no entry", "Checklist governs (only record). Difference: the checklist says an RTU is scheduled, while neither SOC log nor the equipment register carries the site — a register gap of 1 site (EX-01)."],
    ["Cravenwood High", "Waiver status", "Checklist §6.1 'waiver eligible [X] Marked' + §6.4/§8 'Standards Engineering concurrence (pending signature)'; §7 'No open items in ... 6'", "Checklist governs the state of the file: eligibility marked, disposition UNSIGNED. Difference: §6.4 says pending, §7 says no open items in Section 6 — the two conflict; §6.4 and the blank signature block govern (EX-05)."],
    ["Darnwick Elementary", "Installed model", "Checklist page 1 header and cover sheet ('Arvexa PV-750'); §2.3 note ('Arvexa PV-750 factory profile')", "Checklist governs; consistent in both places. No application document exists in the file set for this array."],
    ["Darnwick Elementary", "Nameplate kW", "Checklist cover sheet 640 kW; page 1 header 640 kW; §1.2 'modules ... at design'", "Agree (640 kW). No difference."],
    ["Darnwick Elementary", "CEL edition / row", "Checklist §6 states no edition and no row; CEL-2025-Q2: no row; CEL-2024-Q4: no row", "CEL governs. Difference is total: the checklist asserts a batch-level disposition, the CEL contains no supporting row (EX-04)."],
    ["Darnwick Elementary", "Application ID", "Not stated on checklist; absent from ICQ exports; absent from withdrawal log", "No source on file. Derived reference used (EX-02)."],
    ["Darnwick Elementary", "Telemetry status", "Checklist §5.1–5.4 'Pending' ('RTU allocation not yet scheduled'); SOC PTO-Hold Log: no entry; equipment register: no entry", "Checklist governs; register gap (EX-01)."],
    ["Darnwick Elementary", "Waiver status", "Checklist §6 'waiver eligible' marked, unmarked 'scheduled'/'completed', with copy-forward note; Standards Engineering review 'Pending'", "Checklist governs as to state: pre-mark asserted, no disposition signed. The pre-mark is not supported by the CEL and is withdrawn (§11)."],
    ["Holcott Library", "Installed model", "Checklist cover sheet ('Selvix SV-720 ¹') and footnote ¹; §F basis note", "Checklist governs; consistent. No application document in the file set."],
    ["Holcott Library", "Nameplate kW", "Checklist cover sheet '510 kW'", "Single source — no conflict."],
    ["Holcott Library", "CEL edition / row", "Checklist footnote: 'listed in CEL-2024-Q4 (published 10/31/2024)'; CEL-2024-Q4 row SV-720 exists; CEL-2025-Q2 no row; CEL-2025-Q2 change summary records 2 models removed", "CEL-2025-Q2 governs on the anchor date. Difference: the checklist cites an edition that was superseded 75 days before the checklist date (04/30/2025 → 06/17/2025) and removed the listing — a difference of one edition, and it is dispositive."],
    ["Holcott Library", "Application ID", "Not stated; absent from ICQ exports; absent from withdrawal log", "No source on file. Derived reference used (EX-02); the checklist's owner is 'Field Services', not the Program Office."],
    ["Holcott Library", "Telemetry status", "Checklist §E-1/E-2/E-4 'Pending'; §G item 1 'RTU allocation pending — equipment not allocated'; SOC PTO-Hold Log: no entry; equipment register: no entry", "Checklist governs; register gap (EX-01)."],
    ["Holcott Library", "Waiver status", "Checklist §F '[X] Witness test: waiver eligible', basis 'footnote reference recorded', final determination 'reserved to Standards Engineering'; countersignature pending", "Checklist governs as to state: eligibility asserted on a superseded-edition footnote, no disposition signed. Eligibility assertion is wrong on the CEL; corrected here and on the wiki (§11)."],
    ["Lockmere Middle", "Installed model / quantity", "Checklist cover sheet 'Torvane Electric TE-180K', '4 × TE-180K'; §2 rows (model, serials, firmware)", "Consistent. Checklist governs."],
    ["Lockmere Middle", "Nameplate kW", "Checklist cover sheet 720 kW; §1 '720 kW DC; 720 kW AC aggregate at PCC'", "Agree (720 kW); 4 × 180 = 720. No difference."],
    ["Lockmere Middle", "CEL edition / row", "Checklist cover sheet 'CEL-2025-Q2 (published 04/30/2025)'; §2 'UL 1741-SB, effective 12/09/2024'; CEL-2025-Q2 Inverters tab (12/09/2024)", "All three agree exactly. No difference."],
    ["Lockmere Middle", "Application ID", "Checklist PXA-2024-0793 (only source); absent from ICQ 07/14/2025 exports", "Single source; queue gap (EX-02)."],
    ["Lockmere Middle", "Telemetry status", "Checklist §6 'Pass' (RTU-LKM-171-04; SOC ticket TKT-25-04188; live since 06/17/2025 15:20); SOC PTO-Hold Log: no entry (consistent — the site is not held for telemetry); equipment register: no entry (consistent — equipment installed)", "Checklist and SOC records agree. No difference."],
    ["Lockmere Middle", "Waiver status", "Checklist §7 'waiver eligible' marked AND 'witness attendance required'; §9 Standards Engineering review blank", "Checklist governs; internally inconsistent (EX-05). Disposition UNSIGNED either way."],
    ["Marden Falls WRF", "Installed model / quantity", "Checklist page 1 'Solmery Power SM-245K-3P', 'four (4) SM-245K-3P inverters'", "Consistent. No serials recorded (EX-06)."],
    ["Marden Falls WRF", "Nameplate kW", "Checklist 'Nameplate: 980 kW'; row '980 kW AC aggregate'", "Agree (980 kW); 4 × 245 = 980. No difference."],
    ["Marden Falls WRF", "CEL edition / row", "Checklist 'CEL-2025-Q2 (published 04/30/2025)'; CEL-2025-Q2 Inverters tab (01/27/2025)", "Agree. No difference."],
    ["Marden Falls WRF", "Application ID", "Not stated; absent from ICQ exports", "No source on file; derived reference (EX-02)."],
    ["Marden Falls WRF", "Telemetry status", "Checklist 'Telemetry provisioning (RTU + SCADA) — Pass ... verified end-to-end with SOC per TCS-02 §5'; SOC PTO-Hold Log: no entry (consistent); equipment register: no entry (consistent)", "Agree — telemetry closed. No difference."],
    ["Marden Falls WRF", "Waiver status", "Checklist 'waiver eligible — pre-marked, copy-forward disposition'; 'Standards Engineering review ... Pending'", "Pre-mark plus pending signature. Eligibility supportable on the CEL; disposition reserved."],
    ["Tresbay CC", "Installed model / quantity", "Checklist header 'Vexlar Energy VX-140C (4 × 140 kW)'; row '4 × 140 kW = 560 kW aggregate'", "Consistent."],
    ["Tresbay CC", "Nameplate kW", "Checklist 'Capacity: 560 kW'; 'Nameplate: 560 kW'", "Agree (560 kW). No difference."],
    ["Tresbay CC", "CEL edition / row", "Checklist 'Certified Equipment List 2025-Q2' / 'current CEL edition' (no publication date); CEL-2025-Q2 Inverters tab (09/16/2024)", "CEL governs; the checklist omits the edition date but names the right edition. No substantive difference."],
    ["Tresbay CC", "Application ID", "Checklist PXA-2025-0061 (only source); absent from ICQ exports", "Single source; queue gap (EX-02)."],
    ["Tresbay CC", "Telemetry status", "Checklist 'Pending — RTU awaiting delivery'; SOC PTO-Hold Log: no entry; equipment register: no entry", "Checklist governs; register gap (EX-01)."],
    ["Tresbay CC", "Waiver status", "Checklist '[X] Waiver eligible — copy-forward from prior municipal-array checklist'; '[ ] Witness test completed on: N/A'; Standards Engineering 'Pending'", "Pre-mark only; disposition unsigned. Carriage call correct, reasoning defective (EX-04)."],
], widths=[0.95, 0.95, 2.55, 2.3], font=7.0)

doc.save(OUT)
print("part 2 written", os.path.getsize(OUT))
