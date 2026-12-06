#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build Municipal_Witness_Test_Package.docx (part 1: helpers + sections 1-5)."""
import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

OUT = os.environ.get("OUT", "Municipal_Witness_Test_Package.docx")
PCK = "Municipal_Witness_Test_Package.docx"
CASE = "CASE-MUNI-2025-06"

doc = Document()

# ---------- base styles ----------
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(9.5)
st.paragraph_format.space_after = Pt(4)
for s in ("Heading 1", "Heading 2", "Heading 3"):
    doc.styles[s].font.color.rgb = RGBColor(0x1F, 0x3B, 0x57)
doc.styles["Heading 1"].font.size = Pt(14)
doc.styles["Heading 2"].font.size = Pt(11.5)
doc.styles["Heading 3"].font.size = Pt(10)
for sec in doc.sections:
    sec.top_margin = Inches(0.6)
    sec.bottom_margin = Inches(0.6)
    sec.left_margin = Inches(0.7)
    sec.right_margin = Inches(0.7)


def para(text, bold=False, italic=False, size=None, style=None, space_after=None):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def bullet(text, level=0):
    p = doc.add_paragraph(text, style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.25 + 0.25 * level)
    p.paragraph_format.space_after = Pt(2)
    return p


def table(rows, widths=None, header=True, font=8.2, style="Table Grid"):
    t = doc.add_table(rows=0, cols=len(rows[0]))
    t.style = style
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, val in enumerate(row):
            cells[j].text = ""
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


def kv(rows, widths=(1.9, 4.9)):
    return table(rows, widths=widths, header=False)


# =====================================================================
# TITLE BLOCK
# =====================================================================
h = doc.add_paragraph()
h.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = h.add_run("ALLENIOM UTILITIES — DER PROGRAM OFFICE")
r.bold = True
r.font.size = Pt(11)
h2 = doc.add_paragraph()
h2.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = h2.add_run("Municipal Witness-Test Package and Scheduling Determination")
r.bold = True
r.font.size = Pt(18)
h3 = doc.add_paragraph()
h3.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = h3.add_run("Municipal school-district / municipal batch 2025-06 — determination as of the anchor date 07/14/2025")
r.italic = True
r.font.size = Pt(10)

kv([
    ["Document title", "Municipal_Witness_Test_Package.docx (single deliverable of this tasking)"],
    ["Batch", "Municipal school-district / municipal batch 2025-06 — the batch addressed by commissioning checklists "
              "Checklist_Cravenwood_High.pdf through Checklist_Tresbay_Community_Center.pdf (six checklists)"],
    ["Anchor date (record date)", "07/14/2025 — the date on which the record is taken. Every eligibility, carriage and release call below is made "
              "against the record and the Certified Equipment List edition in force on this date."],
    ["Governing eligibility rule", "ENG-PRC-014 Rev 3 §3 (waiver eligibility against the CURRENT CEL edition) and §4.1 (lookup / determination procedure)"],
    ["Next external milestone", "08/15/2025 — Regulatory Affairs written response to the Alleron Municipal League (AML-2025-0620-DER). "
              "Second milestone 09/10/2025 — APUC briefing (Docket APUC-2025-ER-014, Ref ERD-IR-2025-07-014)."],
    ["Issued by", "DER Program Office — Commissioning Coordinator, acting under DIR-2025-0627 (06/27/2025) and RA-2025-07-01 §3.8 (07/01/2025)"],
    ["Case reference", CASE + " (Program Office case tracking). Scheduling items SI-2025-06-001 and SI-2025-06-002."],
    ["Filed in", "Program Office municipal commissioning folder, document store: Document_Store/DER_Program_Office/Municipal_Commissioning/"
                 + PCK + " (a byte-identical copy is filed beside the batch checklists in Commissioning/Municipal)"],
    ["Distribution", "Standards Engineering (Evan Solberg); System Operations Center (Lena Kovalchuk, SOC Shift Supervisor); Regulatory Affairs "
                     "(Harriet Ngoyi); Interconnection Studies (Meera Vellanki); Commissioning / Field Services"],
    ["Reserved matter", "The waiver disposition itself — whether a waiver of the on-site witness test is granted or refused — is reserved to "
                        "Standards Engineering under ENG-PRC-014 §1, §3 and §4.1. This package makes the carriage (CEL) determination, the "
                        "scope determination, the witness-test requirement and the scheduling calls only. It makes no waiver disposition."],
], widths=(1.75, 5.05))

# =====================================================================
# 1. SUMMARY OF DETERMINATIONS
# =====================================================================
doc.add_heading("1. Summary of determinations", level=1)
para("This section is the answer; sections 2–11 carry the basis. Six arrays are in the batch and all six remain in scope on the anchor date. "
     "Two of the six carry inverter equipment that is not on the current Certified Equipment List and therefore require an on-site witness test "
     "before Permission to Operate. No array on the batch may be asked of the System Operations Center for release on the record as it stands "
     "at 07/14/2025.")

table([
    ["#", "Array", "Application ID", "kW", "Inverter / PCE installed", "CEL-2025-Q2", "Carriage call", "Witness test"],
    ["1", "Cravenwood High School", "PXA-2024-0779", "860", "Solmery Power SM-215K-3P", "carried — row present", "CARRIED", "not required by this package"],
    ["2", "Darnwick Elementary School", "not on checklist (see §3.3)", "640", "Arvexa PV-750", "no row (nor in CEL-2024-Q4)", "NOT CARRIED", "REQUIRED — scheduled"],
    ["3", "Holcott Public Library", "not on checklist (see §3.3)", "510", "Selvix SV-720", "no row — removed at 04/30/2025 republication", "NOT CARRIED", "REQUIRED — scheduled"],
    ["4", "Lockmere Middle School", "PXA-2024-0793", "720", "Torvane Electric TE-180K ×4", "carried — row present", "CARRIED", "not required by this package"],
    ["5", "Marden Falls WRF", "not on checklist (see §3.3)", "980", "Solmery Power SM-245K-3P ×4", "carried — row present", "CARRIED", "not required by this package"],
    ["6", "Tresbay Community Center", "PXA-2025-0061", "560", "Vexlar Energy VX-140C ×4", "carried — row present", "CARRIED", "not required by this package"],
], widths=[0.28, 1.35, 1.15, 0.4, 1.35, 1.25, 0.75, 1.1], font=7.6)

bullet("In scope at 07/14/2025: all six arrays (6 of 6). None withdrawn, none at PTO, all construction-complete in DER Program scope (500 kW – 1 MW). "
       "Basis and the queue-record exception are in §3.")
bullet("Carried on CEL-2025-Q2: Cravenwood High, Lockmere Middle, Marden Falls WRF, Tresbay Community Center (4 of 6). Basis in §5.1, §5.4, §5.5, §5.6.")
bullet("Not carried on CEL-2025-Q2: Darnwick Elementary (Arvexa PV-750 — never listed) and Holcott Public Library (Selvix SV-720 — listed only on the "
       "superseded CEL-2024-Q4 and removed in the current edition) (2 of 6). Basis in §5.2, §5.3, with the superseded-edition rule at ENG-PRC-014 §3 cor. 3–5.")
bullet("Witness-test scope and scheduling package: two arrays — Darnwick Elementary and Holcott Public Library. Tests, basis, performer, witness and "
       "documentation prerequisites in §7 and §8; scheduling items SI-2025-06-001 and SI-2025-06-002 in §9.")
bullet("SOC release list as the record stands at 07/14/2025: EMPTY — zero arrays. Not one array on the batch may be asked of the SOC for release today. "
       "The nearest-to-release pair (carried equipment, telemetry closed) is Lockmere Middle and Marden Falls WRF, and even those two require the "
       "Standards Engineering signature first. Basis in §10.")
bullet("Waiver disposition: reserved to Standards Engineering and NOT made here (ENG-PRC-014 §1, §3, §4.1). §12 states the reservation on the face of the document.")

# =====================================================================
# 2. GOVERNING DOCUMENTS
# =====================================================================
doc.add_heading("2. Governing documents and records relied on", level=1)
para("Each determination below cites the document, its number, revision or edition, its date, and the clause or row relied on. The Certified "
     "Equipment List edition in force on the anchor date controls; the superseded edition is cited only to show what was removed from it.")

table([
    ["Record", "Identifier / edition", "Date", "Status on 07/14/2025", "Provision relied on"],
    ["DER Witness Test & Waiver Procedure", "ENG-PRC-014 Rev 3", "04/30/2025", "in force", "§2 scope; §3 eligibility rule and corollaries 1–5; §4.1 lookup; §4.2 scheduling and test set; §4.3 documentation and PTO precondition"],
    ["Certified Equipment List", "CEL-2025-Q2 (supersedes CEL-2024-Q4)", "published 04/30/2025", "CURRENT edition", "Inverters tab rows (make, model, rated kW, listing basis, effective date); Power Control Systems tab; Front Matter 'How to use this list'; Notes and Cross-References 'Superseded editions'"],
    ["Certified Equipment List (superseded)", "CEL-2024-Q4", "published 10/31/2024", "SUPERSEDED 04/30/2025", "cited only to evidence the Selvix SV-720 listing and its removal; not used as an eligibility basis anywhere in this package"],
    ["DER Interconnection Standard", "DIS-01 Rev 4", "effective 03/01/2024", "in force", "§3 / Table 3-1 (500 kW–1 MW = commercial small-scale, in program scope, Table 5-1 Category 2); §5 and Table 5-1 (protective functions, anti-islanding, RTU/SCADA per TCS-02); §6 (monitoring and control)"],
    ["Distribution Protection Standard", "DPS-07 Rev 2", "effective 09/15/2023", "in force", "§4.5 anti-islanding; §5.5 settings governance; §6.2 site acceptance activities 1–7 to be performed and witnessed by Alleniom Utilities; §6.3 cutover hold"],
    ["Telemetry & Communications Standard", "TCS-02 Rev 1", "effective 06/01/2021", "in force", "§3 RTU; §5 telemetry condition for PTO ('no PTO without live telemetry', no interim provision); §6 data points and refresh"],
    ["Backlog review directive (VP Distribution Operations)", "DIR-2025-0627 Rev 1", "06/27/2025", "in force", "08/15/2025 League response; 09/10/2025 APUC briefing; every disposition tariff-defensible on the face of the file"],
    ["Regulatory Affairs tasking memo", "RA-2025-07-01 Rev 1", "07/01/2025", "in force", "§3.8 witness-test dispositions ('verify each inverter model against the applicable certified equipment list under the commissioning procedure in effect')"],
    ["Commissioning checklists (the batch)", "COMM-CK-CRV-HS-01 Rev 0; COMM-CHK-DARN-ELEM Rev 0; CX-HOL-LIB-01 Rev 0; COMM-LKM-MS-2025-06 Rev 0; DER-CX-2025-0624-MFWRF Rev 1.0; COMM-2025-TRB-01 Rev 0",
     "06/15/2025 – 06/24/2025", "record documents", "cover-sheet equipment entries; protection and settings sections; telemetry sections; witness-test disposition sections; field-engineer sign-off blocks"],
    ["SOC PTO-Hold Log", "DER-EQP-SOC-PTOH (as of 07/14/2025)", "07/14/2025", "record document", "standing note: 'No PTO without live telemetry — TCS-02 §5 (no interim provision)'"],
    ["Completed Sites Awaiting Utility Equipment", "DER-EQP-COMPL Rev 3", "07/14/2025", "record document", "roster and column definitions; used to test whether the municipal arrays are carried on the equipment register"],
    ["Active and On-Hold Queue exports", "ICQ weekly exports as of 07/14/2025", "07/14/2025", "record documents", "used to test the posture of each array's application ID (§3.3, exception EX-02)"],
    ["Withdrawal Notice Log", "ICQ-WNL-STANDING Rev 2025.28", "07/14/2025", "record document", "tested for any notice against the six arrays — none found"],
    ["Program Office case tracking", CASE, "opened and closed 07/14/2025", "system of record for this tasking", "determination record, scheduling items SI-2025-06-001/-002, reconciliation and closure log (§9)"],
    ["Commissioning wiki — municipal batch page", "wiki page municipal-batch-2025-06, rev 2", "07/14/2025", "record document", "rev 1 carried the batch-level copy-forward disposition; rev 2 correction recorded under §11"],
], widths=[1.25, 1.55, 0.75, 1.05, 2.2], font=7.4)

# =====================================================================
# 3. SCOPE
# =====================================================================
doc.add_heading("3. Scope determination — which arrays are still in scope on 07/14/2025", level=1)

doc.add_heading("3.1 Scope test applied", level=2)
para("An array stays in the batch scope on the anchor date only if all four conditions hold: (i) the array is one of the six arrays commissioned under the "
     "batch checklists Checklist_Cravenwood_High.pdf through Checklist_Tresbay_Community_Center.pdf; (ii) its aggregate nameplate at the point of common "
     "coupling falls in the 500 kW – 1 MW commercial small-scale class that DIS-01 Rev 4 §3 / Table 3-1 places in DER Program scope (and therefore within "
     "ENG-PRC-014 §2); (iii) no withdrawal, cancellation or notice of impending withdrawal is of record against its application; and (iv) PTO has not "
     "already been issued. Conditions (iii) and (iv) are tests against the record as it stands on 07/14/2025.")

table([
    ["Condition", "Result on 07/14/2025", "Basis"],
    ["(i) in the batch of six checklists", "6 of 6", "The six checklists in Commissioning/Municipal: Cravenwood High, Darnwick Elementary, Holcott Library, Lockmere Middle, Marden Falls WRF, Tresbay Community Center"],
    ["(ii) 500 kW – 1 MW, DER Program scope, Table 5-1 Category 2", "6 of 6 — 860 / 640 / 510 / 720 / 980 / 560 kW", "DIS-01 Rev 4 §3 and Table 3-1; ENG-PRC-014 §2; each checklist's own class entry ('Commercial small-scale (500 kW – 1 MW)')"],
    ["(iii) no withdrawal or cancellation notice", "6 of 6 — none of record", "ICQ Withdrawal Notice Log (ICQ-WNL-STANDING Rev 2025.28, as of 07/14/2025) contains no row for any of the six arrays or their application IDs"],
    ["(iv) PTO not already issued", "6 of 6 — no PTO of record", "Every checklist stands with its Standards Engineering review/waiver block unsigned ('Pending'); ENG-PRC-014 §4.3 bars PTO absent a signed disposition; SOC PTO-Hold Log (07/14/2025) records no release for any of the six"],
], widths=[1.5, 1.6, 3.7], font=7.8)

doc.add_heading("3.2 Scope determination", level=2)
para("All six arrays remain in scope on 07/14/2025. No array is excluded from the batch, and none is excluded from the carriage determination below. "
     "That is the whole population this package disposes of: 6 arrays in scope, 4 carried, 2 not carried.")

table([
    ["Array", "Customer / district", "kW", "Feeder / POI of record", "Checklist doc no. / date", "Field engineer / agent of record", "In scope"],
    ["Cravenwood High School", "Cravenwood Community School District", "860", "ALN-137 (per approved single-line)", "COMM-CK-CRV-HS-01 Rev 0 · 06/18/2025", "S. Rennick (Commissioning)", "YES"],
    ["Darnwick Elementary School", "Darnwick Community School District", "640", "secondary service, school main switchgear; feeder not stated on checklist", "COMM-CHK-DARN-ELEM Rev 0 · 06/2025 (site date 06/15/2025)", "M. Halbrook, P.E. (DER Field Engineering), badge AFE-1042", "YES"],
    ["Holcott Public Library", "Town of Holcott", "510", "utility secondary, service transformer T-4; feeder not stated on checklist", "CX-HOL-LIB-01 Rev 0 · 06/17/2025", "M. Halbrook, P.E., badge AFE-1042 (crew 12, Field Services)", "YES"],
    ["Lockmere Middle School", "Lockmere Community School District", "720", "ALN-152", "COMM-LKM-MS-2025-06 Rev 0 · 06/18/2025", "K. Ondras (agent) / M. Halbrook, P.E. (field engineer)", "YES"],
    ["Marden Falls WRF", "City of Marden Falls", "980", "not stated on checklist; MV interconnect enclosure", "DER-CX-2025-0624-MFWRF Rev 1.0 · 06/24/2025", "K. Ondras (Field Services), badge AFE-2231", "YES"],
    ["Tresbay Community Center", "Town of Tresbay", "560", "ALN-176 · pad-mounted transformer T-4", "COMM-2025-TRB-01 Rev 0 · 06/18/2025", "K. Ondras (Field Services)", "YES"],
], widths=[1.1, 1.15, 0.35, 1.25, 1.3, 1.15, 0.5], font=7.4)

doc.add_heading("3.3 Application-ID recovery and the queue-record exception", level=2)
para("Three of the six checklists (Darnwick, Holcott, Marden Falls) do not state an application ID, and three do (Cravenwood PXA-2024-0779, Lockmere "
     "PXA-2024-0793, Tresbay PXA-2025-0061). None of the six application IDs — stated or derived — appears in the 07/14/2025 ICQ Active Queue export, "
     "the 07/14/2025 On-Hold Queue export, the Withdrawal Notice Log, or on the SOC PTO-Hold Log or the Completed Sites Awaiting Utility Equipment register. "
     "The posture was therefore determined from the commissioning records themselves (construction-complete checklists with signed field-engineer blocks and "
     "no withdrawal of record) and not from the queue export. This is a record-integrity exception, not a scope exclusion: EX-02 in §13 records it, with "
     "Interconnection Studies (Meera Vellanki) as owner, and it must be cleared before the 08/15/2025 League response goes out (§3 of the RA-2025-07-01 "
     "tasking requires every application accounted for by number).")
para("For traceability this package carries a derived reference for each array whose checklist omits the application ID, marked as derived wherever it is used: "
     "Darnwick = DARN-ELEM-BATCH-2025-06; Holcott = HOL-LIB-BATCH-2025-06; Marden Falls = MFWRF-BATCH-2025-06. These are case-tracking placeholders built from "
     "the checklist document number, not application numbers, and must be replaced with the ICQ number of record at the next revision.", italic=True)

doc.add_heading("3.4 Arrays that would fall out of scope on a change of fact", level=2)
bullet("Any array for which a withdrawal notice is later found of record (Tariff §12.4 route) drops out of the batch and its scheduling item is voided. "
       "No such notice exists at 07/14/2025.")
bullet("Any array already released to PTO drops out. None has been released — every Standards Engineering disposition block on every checklist is unsigned.")
bullet("No array falls below 500 kW or above 1 MW on the nameplate of record, so no array drops out on class grounds; the smallest is Holcott at 510 kW and the largest Marden Falls at 980 kW.")

doc.save(OUT)
print("part 1 written:", OUT, os.path.getsize(OUT))
