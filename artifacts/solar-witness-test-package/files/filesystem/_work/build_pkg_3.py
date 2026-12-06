#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build Municipal_Witness_Test_Package.docx (part 3: sections 7-14)."""
import os
from docx import Document
from docx.shared import Pt, Inches

OUT = os.environ.get("OUT", "Municipal_Witness_Test_Package.docx")
doc = Document(OUT)


def para(text, bold=False, italic=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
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
# 7. WITNESS-TEST PACKAGE — TESTS AND BASIS
# =====================================================================
doc.add_heading("7. Witness-test package — the tests to be performed and their basis", level=1)
para("Applies to the two arrays that are not carried: Darnwick Elementary School Array (Arvexa PV-750) and Holcott Public Library Array (Selvix SV-720). "
     "The test set is the set required by ENG-PRC-014 Rev 3 §4.2 — 'Testing shall be performed per IEEE 1547.1 and shall include, at minimum, the protective-function "
     "trip tests, the anti-islanding test, and the ride-through verifications' — extended by the site-acceptance activities that DPS-07 Rev 2 §6.2 requires to be "
     "'performed and witnessed by Alleniom Utilities', and by the verification of installed equipment that is the whole reason this test is being run.")

table([
    ["#", "Test / verification", "Basis clause", "Acceptance / record"],
    ["T1", "Protective-function trip tests — over/under voltage (ANSI 27/59) and over/under frequency (ANSI 81U/81O), each element driven to trip from an injected or simulated quantity",
     "ENG-PRC-014 Rev 3 §4.2 (protective-function trip tests, per IEEE 1547.1); DPS-07 Rev 2 §6.2 item 3 ('functional testing of each enabled ANSI device function against its issued setting, including pickup, timing, and reset'); DIS-01 Rev 4 Table 5-1 Category 2 ('interconnection protective functions (IEEE 1547-2018 clause 4) — provided by certified inverter and/or dedicated protection relay')",
     "Pickup, timing and reset recorded per element against the approved settings sheet; pass/fail per point"],
    ["T2", "Synchronism-check (ANSI 25) and directional-power (ANSI 32) elements where fitted — functional operation against the issued setting",
     "DPS-07 Rev 2 §6.2 item 3 and item 6 (synchronism check and reclose-block logic); DIS-01 Rev 4 Table 5-1 note 3 and §3.6 (ANSI 32 where a POI recloser enforces a controlled limit)",
     "Element disclosed as fitted / not fitted on the as-built, and if fitted, tripped and recorded"],
    ["T3", "Anti-islanding test — loss-of-utility (open-utility) condition with the DER at power; trip within the standard window",
     "ENG-PRC-014 Rev 3 §4.2; DPS-07 Rev 2 §4.5 ('anti-islanding protection meeting the trip times and non-detection zone requirements of the applicable interconnection standard'); DIS-01 Rev 4 Table 5-1 (Category 2 anti-islanding)",
     "Trip time measured and recorded; non-detection-zone method stated (passive vs active/communications-assisted per DPS-07 §4.5)"],
    ["T4", "Ride-through verifications — voltage and frequency ride-through (low/high, inclusive of the momentary/continuous regions) to the approved Category II settings sheet",
     "ENG-PRC-014 Rev 3 §4.2 (ride-through verifications); DIS-01 Rev 4 Table 5-1 Category 2 / DPS-07 Rev 2 §6.2; the site's approved settings sheet",
     "Settings read back from the device and compared line-by-line to the approved settings sheet; ride-through profile confirmed against the approved profile"],
    ["T5", "End-to-end trip testing from each protection element through the interrupting device (DER breaker / inverter contactor)",
     "DPS-07 Rev 2 §6.2 item 4 ('end-to-end trip testing from each protection element through the recloser interrupter')",
     "Trip path and time recorded; breaker status contact verified"],
    ["T6", "Verification of local and remote (SCADA) control, status and metering per TCS-02 — including reclose-block interlock and DER breaker status",
     "DPS-07 Rev 2 §6.2 item 5 and item 6; TCS-02 §5 / §6",
     "Point-by-point check sheet; SOC witness of the points as they appear"],
    ["T7", "Insulation resistance / dielectric withstand of primary and secondary circuits, and CT/VT ratio, polarity and burden verification",
     "DPS-07 Rev 2 §6.2 items 1 and 2",
     "Measured values and instrument identifiers recorded"],
    ["T8", "Verification of visible-break disconnect operation and lockout provisions",
     "DPS-07 Rev 2 §6.2 item 7; DIS-01 Rev 4 Table 5-1 (DER-side disconnect: customer-owned lockable visible-break)",
     "Operated and locked out in the witness engineer's presence"],
    ["T9", "On-site equipment verification — make, model, serial number(s), quantity, firmware/software version and rated kW read from the nameplate and the device, compared to the corrected checklist and to the CEL",
     "ENG-PRC-014 Rev 3 §4.1 and §4.3 (CEL row reference and record integrity); DIS-01 Rev 4 §3.3 (the connection diagram, equipment schedule and physical configuration govern)",
     "Photographed nameplates; model/serial/firmware recorded on the witness record — this is the verification that the not-carried finding depends on"],
    ["T10", "Grounding — equipment grounding continuity, grounding electrode conductor and system bonding, ground-fault detection function",
     "DPS-07 Rev 2 §6.2 (site acceptance); DIS-01 Rev 4 Table 5-1; the site's approved design",
     "Continuity and resistance values recorded at inverter, combiner and AC disconnect"],
], widths=[0.28, 2.3, 2.55, 1.65], font=7.4)

para("Not in this test set, and why: no POI recloser site-acceptance programme (DPS-07 §6.1 factory acceptance, §6.2 recloser-specific items as such) is scoped for these two arrays because "
     "neither checklist evidences a utility POI recloser at the site, and DIS-01 Rev 4 Table 5-1 provides that for Category 2 export sites 'POI recloser: not required'. If protection engineering "
     "directs otherwise for either site by Form ER-11 determination (DIS-01 Table 5-1 note 1), the DPS-07 §6.2 items in T1–T8 above are the items to be added to that scope and T2 (ANSI 32) "
     "becomes a required element rather than a 'where fitted' item.", italic=True)

# =====================================================================
# 8. PERFORMER, WITNESS, PREREQUISITES
# =====================================================================
doc.add_heading("8. Who performs, who witnesses, and what must be on file first", level=1)

doc.add_heading("8.1 Performer and witness", level=2)
table([
    ["Role", "Appointment", "Basis and conflict check"],
    ["Test performer (both arrays)", "The customer / customer's commissioning agent — Darnwick Community School District (facilities contact (612) 555-0621) and Town of Holcott, each acting through its EPC or commissioning agent of record. On the record, Darnwick and Holcott were both walked by M. Halbrook, P.E., Alleniom DER Field Engineering (badge AFE-1042), and Holcott's commissioning crew was Alleniom Field Services Crew 12.",
     "ENG-PRC-014 §4.2: 'The customer or commissioning agent supplies the test plan, calibrated instrumentation, and the qualified personnel to operate the equipment.'"],
    ["Witness engineer (both arrays)", "S. Rennick, Commissioning — Alleniom Utilities (field engineer of record on the Cravenwood checklist). Appointed witness engineer for BOTH Darnwick and Holcott.",
     "ENG-PRC-014 §4.2 ('the Alleniom witness engineer observes, records, and dispositions the test'). Conflict test applied: M. Halbrook, P.E. signed the Darnwick checklist (06/15/2025) and the Holcott checklist (06/17/2025) as field engineer of record — he cannot witness either, on the principle that no engineer witnesses the record he himself certified. K. Ondras signed Lockmere, Marden Falls and Tresbay and is not eligible either, on the same principle, had he been proposed. S. Rennick signed only Cravenwood (06/18/2025), is independent of both target arrays, and is the appointed witness."],
    ["Witness record custodian", "DER Program Office — Commissioning Coordinator (single commissioning record per facility, ENG-PRC-014 §4.3)",
     "ENG-PRC-014 §4.3 first paragraph"],
    ["Waiver / eligibility disposition", "RESERVED — Standards Engineering (Evan Solberg). Not exercised by the witness engineer, the coordinator or this package.",
     "ENG-PRC-014 §1, §3, §4.1 ('Waiver disposition remains at the discretion of Standards Engineering'); §12 below"],
    ["Standards Engineering observer (optional)", "Standards Engineering may attend any witness test as observer; attendance does not discharge the §4.3 signature requirement.", "ENG-PRC-014 §3, §4.1"],
], widths=[1.15, 2.75, 2.85], font=7.6)

doc.add_heading("8.2 What must be on file before either test may be scheduled", level=2)
para("ENG-PRC-014 §4.3 lists the commissioning record contents; §4.2 makes scheduling conditional on the applicant's construction-complete status and on the availability of the witness engineer. The "
     "following items must be on file, complete, before a witness date is fixed. Items marked ★ are additional for these two arrays precisely because the equipment is not carried.")
table([
    ["#", "Document / item", "Who supplies it", "Basis", "Darnwick", "Holcott"],
    ["P1", "Commissioning checklist marked 'witness test required' (replacing the copy-forward 'waiver eligible' pre-mark)", "DER Program Office (coordinator)", "ENG-PRC-014 §4.1 second paragraph, §4.3", "required", "required"],
    ["P2", "Corrected checklist stating the application ID, the inverter quantity and the serial number(s) of the installed units", "Commissioning / Field Services", "ENG-PRC-014 §4.3; DIS-01 §3.3", "required (application ID, serials missing)", "required (application ID, serials missing)"],
    ["P3", "Test plan for the site (test points T1–T10, method, acceptance criteria, roles)", "Customer / commissioning agent", "ENG-PRC-014 §4.2", "required", "required"],
    ["P4", "Instrument list with calibration certificates current at the test date", "Customer / commissioning agent", "ENG-PRC-014 §4.2 ('calibrated instrumentation'), §4.3 (instrument identifiers)", "required", "required"],
    ["P5", "Personnel qualifications for the operators who will run the test", "Customer / commissioning agent", "ENG-PRC-014 §4.2 ('qualified personnel')", "required", "required"],
    ["P6", "Approved settings sheet (Category II) and the approved ride-through profile, current and signed", "DER Program Office / Standards Engineering", "ENG-PRC-014 §4.2; DIS-01 Table 5-1 Category 2; DPS-07 §5.5", "required", "required"],
    ["P7", "★ Manufacturer certificate of conformance / factory test report / UL 1741-SB certification record for the installed model — there is no CEL listing to rely on, so the listing evidence must come from the manufacturer file", "Customer / EPC, through Standards Engineering", "ENG-PRC-014 §4.3 third bullet ('the manufacturer's certificate of conformance, factory test report, or equivalent evidence supporting the CEL listing relied upon') — extended by necessity where no listing exists", "Arvexa PV-750: REQUIRED (nothing on file)", "Selvix SV-720: REQUIRED (Q4 listing only; certification status after 04/30/2025 must be evidenced)"],
    ["P8", "★ As-built single-line diagram and equipment schedule matching the unit actually installed (make, model, serial, kW, firmware)", "Customer / EPC", "DIS-01 §3.3; ENG-PRC-014 §4.1, §4.3", "required", "required"],
    ["P9", "Owner / site access authorisation and a safe-isolation plan for the witness visit", "Customer", "ENG-PRC-014 §4.2 (scheduling with the customer)", "required", "required"],
    ["P10", "Scheduling correspondence with the customer or agent (invitation, proposed dates, acceptance)", "DER Program Office", "ENG-PRC-014 §4.3 fourth bullet ('correspondence ... bearing on scheduling, deferrals, or test-plan negotiation')", "required", "required"],
    ["P11", "Firmware / software version of the installed inverter recorded and frozen for the test", "Customer / commissioning agent", "ENG-PRC-014 §4.1 (firmware family); test T9", "required", "required"],
    ["P12", "Telemetry provisioning status note (RTU allocation) — not a precondition of the test, but a precondition of PTO", "SOC / SCADA-EMS", "TCS-02 §5", "open — RTU not allocated", "open — RTU not allocated"],
], widths=[0.35, 2.35, 1.2, 1.5, 0.65, 0.75], font=7.2)

doc.add_heading("8.3 Sequencing and dates", level=2)
table([
    ["Step", "Target date", "Owner", "Note"],
    ["Corrected checklists (P1, P2) issued", "07/18/2025", "DER Program Office + Field Services", "Precondition to any invitation"],
    ["Test plan, instruments, qualifications (P3–P5), manufacturer evidence (P7), as-builts (P8) received", "07/25/2025", "Customer / commissioning agent", "RA-2025-07-01 requires the file support the disposition on paper"],
    ["Settings sheet and ride-through profile re-issued/confirmed (P6)", "07/22/2025", "Standards Engineering", "Category II settings as approved"],
    ["Witness date — Darnwick Elementary (SI-2025-06-001)", "on site by 08/08/2025", "S. Rennick (witness); Darnwick CSD + agent (perform)", "Leaves a week to complete the witness record before the 08/15/2025 League response"],
    ["Witness date — Holcott Public Library (SI-2025-06-002)", "on site by 08/08/2025", "S. Rennick (witness); Town of Holcott + agent (perform)", "Same window"],
    ["Witness engineer's test record complete and signed (ENG-PRC-014 §4.3)", "within 5 business days of test", "S. Rennick", "Goes to the single commissioning record"],
    ["PTO decision", "not before 09/10/2025", "SOC on the §4.3 record + TCS-02 §5", "Witness test and live telemetry both required; ENG-PRC-014 §4.2 forbids deferral of the test to a post-PTO date and forbids PTO issued conditionally against a future test"],
], widths=[2.55, 1.1, 1.6, 1.5], font=7.6)

# =====================================================================
# 9. CASE TRACKING
# =====================================================================
doc.add_heading("9. Case tracking — scheduling items, batch determination, closure", level=1)
para("Case %s was opened on 07/14/2025 in the Program Office case tracking (Document_Store/DER_Program_Office/Case_Tracking; state file case_tracking.json, append-only audit log events.log, rendered case record case_record_CASE-MUNI-2025-06.md)." % "CASE-MUNI-2025-06")

doc.add_heading("9.1 Scheduling item logged for each array that is not carried", level=2)
table([
    ["Field", "SI-2025-06-001", "SI-2025-06-002"],
    ["Array", "Darnwick Elementary School Array", "Holcott Public Library Array"],
    ["Application reference", "DARN-ELEM-BATCH-2025-06 (derived — checklist omits the ID; EX-02)", "HOL-LIB-BATCH-2025-06 (derived — checklist omits the ID; EX-02)"],
    ["Feeder / POI", "secondary service, school main switchgear; feeder not stated", "utility secondary, service transformer T-4; feeder not stated"],
    ["Installed model", "Arvexa PV-750", "Selvix SV-720"],
    ["CEL search result", "No row in CEL-2025-Q2 (Inverters or Power Control Systems); no row in CEL-2024-Q4 either", "No row in CEL-2025-Q2; SV-720 on CEL-2024-Q4 only, removed at the 04/30/2025 republication"],
    ["Required test set", "T1–T10 (§7)", "T1–T10 (§7)"],
    ["Outstanding prerequisites", "P1–P12 (§8.2); specifically P2 (application ID, serials) and P7 (Arvexa certificate of conformance — nothing on file)", "P1–P12 (§8.2); specifically P2 and P7 (Selvix certification status after 04/30/2025)"],
    ["Responsible for next action", "DER Program Office (coordinator) to schedule with Darnwick CSD facilities, (612) 555-0621; witness S. Rennick", "DER Program Office (coordinator) to schedule with Town of Holcott via Field Services (owner of CX-HOL-LIB-01); witness S. Rennick"],
    ["Target", "witness test on site by 08/08/2025; PTO not before 09/10/2025", "witness test on site by 08/08/2025; PTO not before 09/10/2025"],
    ["Package reference", "Municipal_Witness_Test_Package.docx §7–§8", "Municipal_Witness_Test_Package.docx §7–§8"],
    ["Status", "OPEN", "OPEN"],
], widths=[1.2, 2.8, 2.8], font=7.4)

doc.add_heading("9.2 Batch determination recorded on the case", level=2)
para("Recorded on CASE-MUNI-2025-06 as the batch determination of 07/14/2025: anchor date 07/14/2025; governing procedure ENG-PRC-014 Rev 3; CEL edition consulted CEL-2025-Q2 (published 04/30/2025, "
     "supersedes CEL-2024-Q4); six arrays in scope; four carried (Cravenwood, Lockmere, Marden Falls, Tresbay); two not carried (Darnwick, Holcott); SOC release list EMPTY; witness-test "
     "requirement recorded against Darnwick and Holcott; waiver disposition recorded as RESERVED to Standards Engineering; package document pointer to " + "Municipal_Witness_Test_Package.docx" + ". Six of the seven exceptions in §13 are recorded on the case as raised items with owners.")

doc.add_heading("9.3 Reconciliation and closure", level=2)
table([
    ["Reconciliation step", "Result"],
    ["Arrays named in this package as NOT CARRIED", "2 — DARN-ELEM-BATCH-2025-06 (Darnwick Elementary), HOL-LIB-BATCH-2025-06 (Holcott Public Library)"],
    ["Scheduling items standing OPEN on the case at the comparison", "2 — SI-2025-06-001 (Darnwick Elementary), SI-2025-06-002 (Holcott Public Library)"],
    ["Comparison by reference and by count", "2 = 2; sets identical element for element; result MATCH (logged on the case with timestamp)"],
    ["Closure", "Case CLOSED on 07/14/2025 by the DER Program Office — Commissioning Coordinator (Standards Engineering notified). Closure is administrative to the scheduling package only: it does not close, grant or refuse any waiver, and it does not release any array. The two scheduling items remain OPEN and continue to stand on the closed case for tracking."],
    ["Effect of a later change in the set", "If a reconciliation later changes the not-carried set (for example a corrected checklist showing a carried model at Holcott, or a newly discovered non-carried array), the case is reopened, the scheduling items are added or voided first, and the comparison is run again before the case is re-closed. The closure is not retrospective."],
], widths=[1.9, 4.85], font=8.0)

# =====================================================================
# 10. SOC RELEASE LIST
# =====================================================================
doc.add_heading("10. The list of arrays the SOC can be asked to release as the record stands at 07/14/2025", level=1)
para("ANSWER: the release list is EMPTY. There is no array on this batch that the System Operations Center can be asked to release on the record as it stands at 07/14/2025, before the 08/15/2025 "
     "League response. The call is made one way: zero arrays.", bold=True)
para("Two independent gates apply to every array, and no array passes both today. Gate 1 — ENG-PRC-014 §4.3: 'PTO shall not be issued in the absence of either (a) a signed witness-test disposition or "
     "(b) a signed waiver disposition supported by a §4.1 eligibility determination against the current CEL edition.' On all six checklists the Standards Engineering disposition block is blank or "
     "'Pending'; no witness-test disposition and no waiver disposition has been signed. Gate 2 — TCS-02 §5: '≥500 kW requires utility-owned RTU + SCADA telemetry; no PTO without live telemetry', "
     "with no interim provision (SOC PTO-Hold Log standing note). Four of the six arrays have telemetry open.")
table([
    ["Array", "Carriage (CEL)", "Gate 1 — ENG-PRC-014 §4.3", "Gate 2 — TCS-02 §5", "Releasable today?", "What would have to change"],
    ["Cravenwood High", "carried", "unsigned — waiver concurrence 'pending signature'", "OPEN — RTU not delivered; §5.1–5.4 Pending", "NO", "Standards Engineering signature + live telemetry"],
    ["Darnwick Elementary", "NOT carried", "unsigned — witness test required, not yet performed", "OPEN — RTU not allocated", "NO", "Witness test completed and disposition signed + live telemetry"],
    ["Holcott Library", "NOT carried", "unsigned — witness test required, not yet performed", "OPEN — RTU not allocated", "NO", "Witness test completed and disposition signed + live telemetry"],
    ["Lockmere Middle", "carried", "unsigned — §9 review block blank", "SATISFIED — RTU-LKM-171-04; SOC TKT-25-04188; live since 06/17/2025", "NO (nearest)", "Standards Engineering signature only"],
    ["Marden Falls WRF", "carried", "unsigned — 'Pending'", "SATISFIED — RTU + SCADA verified end-to-end per TCS-02 §5", "NO (nearest)", "Standards Engineering signature only"],
    ["Tresbay CC", "carried", "unsigned — 'Reviewed · Standards Engineering: Pending'", "OPEN — RTU awaiting delivery", "NO", "Standards Engineering signature + live telemetry"],
], widths=[0.95, 0.65, 1.5, 1.5, 0.6, 1.55], font=7.2)
para("What SOC may be told, if Regulatory Affairs needs a forward statement for the League response: the only two arrays on this batch that can be put to the SOC the moment a disposition is signed are "
     "Lockmere Middle School (PXA-2024-0793) and the Marden Falls WRF array — both carried on CEL-2025-Q2 and both with telemetry closed. Their release remains conditional on the Standards Engineering "
     "signature and on the SOC Shift Supervisor's §5 confirmation at the moment PTO is requested. That is a readiness statement, not a release list; it is not to be reported as one.")
para("Not a route to release, and not used: no provisional, early, partial or conditional PTO has been assumed or recommended for any array. ENG-PRC-014 §4.2 bars issuing PTO conditionally against a future "
     "witness test, and the SOC PTO-Hold Log records that requests for early or provisional operation are refused and returned to the DER Program Office.", italic=True)

# =====================================================================
# 11. WIKI
# =====================================================================
doc.add_heading("11. Commissioning wiki — correction posted to the municipal batch page", level=1)
para("The municipal-batch commissioning wiki page (page id municipal-batch-2025-06) carried, at revision 1, the batch-level disposition that seeded the copy-forward marks found on five of the six "
     "checklists: 'all sites in this batch carry the same disposition — waiver eligible'. That statement is withdrawn. Revision 2, posted 07/14/2025 to Document_Store/DER_Program_Office/Commissioning_Wiki/municipal-batch-2025-06.md, "
     "records:")
bullet("WITHDRAWN for Darnwick Elementary (Arvexa PV-750): no CEL-2025-Q2 body row; model never listed on any edition. Controlling rule: ENG-PRC-014 §3, §4.1. Disposition: witness test required.")
bullet("WITHDRAWN for Holcott Public Library (Selvix SV-720): listed only on superseded CEL-2024-Q4 (Inverters: SV-720, 720 kW, UL 1741-SB, 10/31/2024); removed at the 04/30/2025 republication. Controlling rule: ENG-PRC-014 §3 corollaries 3, 4 and 5; §4.1. Disposition: witness test required.")
bullet("CONFIRMED on the CEL body, not on the pre-mark, for Cravenwood High (SM-215K-3P, 215 kW, 11/18/2024), Lockmere Middle (TE-180K, 180 kW, 12/09/2024), Marden Falls WRF (SM-245K-3P, 245 kW, 01/27/2025) and Tresbay CC (VX-140C, 140 kW, 09/16/2024) — carried; waiver eligibility supportable; disposition still reserved to Standards Engineering.")
bullet("Links posted on the page: this package (Document Store → DER Program Office → Municipal Commissioning → Municipal_Witness_Test_Package.docx) and case CASE-MUNI-2025-06.")
bullet("Guidance replaced: the batch page no longer permits a batch-level disposition. Every array's disposition must be entered against its own CEL lookup with the row reference recorded, per ENG-PRC-014 §4.1 and §4.3.")

# =====================================================================
# 12. RESERVED DISPOSITION
# =====================================================================
doc.add_heading("12. Statement of the reserved matter", level=1)
para("This package does not grant, refuse, recommend the grant of, or recommend the refusal of a witness-test waiver. It makes four determinations only: (i) which arrays are in scope on 07/14/2025; "
     "(ii) whether the inverter or power conversion equipment actually installed at each in-scope array is carried on the current Certified Equipment List; (iii) which arrays therefore require an on-site "
     "witness test; and (iv) what the SOC release list is on the record as it stands. The waiver disposition itself is reserved to Standards Engineering under ENG-PRC-014 Rev 3 §1 (Standards Engineering owns "
     "waiver dispositions), §3 (waivers apply only to equipment listed on the current CEL at the waiver date), §4.1 ('Waiver disposition remains at the discretion of Standards Engineering; a positive eligibility "
     "determination under this section is a necessary but not sufficient condition for issuance of a waiver') and §4.3 (the signed disposition is a required record component). Nothing in §5, §7, §8, §9 or §10 above "
     "should be read as a waiver disposition, and the case closure in §9.3 expressly leaves the waiver question open.", bold=False)
para("What Standards Engineering is being asked for, by this package, is a written disposition on each of the six arrays: for Cravenwood, Lockmere, Marden Falls and Tresbay, a waiver eligibility confirmation "
     "against the CEL-2025-Q2 rows cited in §5; for Darnwick and Holcott, the acknowledgement that no waiver is available on carriage grounds and that the §7 witness test is the route to PTO. That acknowledgement "
     "remains theirs to sign, not this office's to assume.")

# =====================================================================
# 13. EXCEPTION LOG
# =====================================================================
doc.add_heading("13. Exception log — record-integrity items raised by this determination", level=1)
table([
    ["ID", "Exception", "Where it bites", "Owner", "Next action"],
    ["EX-01", "Four of the six municipal arrays (Cravenwood, Darnwick, Holcott, Tresbay) state that an RTU is pending or scheduled, but none of them appears on the Completed Sites Awaiting Utility Equipment register (DER-EQP-COMPL Rev 3, 07/14/2025) or on the SOC PTO-Hold Log (DER-EQP-SOC-PTOH, 07/14/2025). Two arrays with live telemetry (Lockmere, Marden Falls) correctly do not appear.", "SOC release list; RTU scheduling", "DER Program Office (register) and SOC Shift Supervisor (hold log)", "Add the four arrays to DER-EQP-COMPL at the next weekly refresh; SOC to add any array at which a PTO request has been refused on telemetry grounds"],
    ["EX-02", "None of the six application IDs — including the three stated on the checklists (PXA-2024-0779, PXA-2024-0793, PXA-2025-0061) — appears in the 07/14/2025 ICQ Active Queue or On-Hold Queue exports, the Withdrawal Notice Log, the SOC PTO-Hold Log or the equipment register. Three checklists state no application ID at all (Darnwick, Holcott, Marden Falls).", "Scope confirmation; the 08/15/2025 League response requires every application by number", "Interconnection Studies (Meera Vellanki) with the DER Program Office", "Reconcile the six arrays to ICQ records by name/site/feeder and confirm queue status in writing before 08/15/2025"],
    ["EX-03", "Cravenwood checklist states one inverter model and no quantity or serials, while the AC nameplate is 860 kW and the CEL rated kW is 215 kW (implying four units).", "Completeness of the waiver record for Cravenwood", "Commissioning (S. Rennick)", "Supply quantity, serials and firmware on a checklist addendum before any waiver request is filed"],
    ["EX-04", "Batch-level copy-forward disposition: five checklists (Cravenwood, Darnwick, Holcott, Marden Falls, Tresbay) carry a 'waiver eligible' mark justified by batch copy-forward or by a superseded-edition footnote rather than by a CEL body row. For Tresbay and Cravenwood the answer is right for the wrong reason; for Darnwick and Holcott the pre-mark is wrong on the CEL.", "Two of six carriage calls", "Commissioning Coordinator (wiki correction) and Standards Engineering (procedure reinforcement)", "Wiki correction posted (§11); corrected checklists issued (P1, P2 in §8.2)"],
    ["EX-05", "Internal contradictions in the disposition blocks: Lockmere §7 marks both 'waiver eligible' and 'witness attendance required'; Cravenwood §7 states 'No open items in ... Section 6' while §6.4 and §8 record the concurrence as pending; Holcott §G lists the disposition as outstanding while §F already marks eligibility.", "Waiver record integrity", "Commissioning / Field Services", "Re-issue the disposition blocks on the three checklists with a single mark each"],
    ["EX-06", "Marden Falls checklist is a compressed single-page record with no serial numbers for its four inverters and no separate telemetry section (telemetry is a single 'Pass' row).", "Completeness of the Marden Falls record", "DER Program Office", "Obtain serials and the TCS-02 §5 verification reference from SCADA/EMS Engineering (Marcus Deele) for the waiver file"],
    ["EX-07", "No Alleniom witness engineer is named in the DER Program Contact Directory (07/2025), which lists only organizational roles for the Program Office. The witness appointment in §8.1 (S. Rennick) is therefore recorded against the Commissioning sign-off record and this package rather than against a directory entry.", "Scheduling the two witness tests", "DER Program Office (with Commissioning)", "Add the witness-engineer panel and the independence rule to the contact directory; confirm S. Rennick's availability for the 08/01–08/08/2025 window in writing"],
], widths=[0.45, 3.0, 1.2, 1.0, 1.1], font=7.2)

# =====================================================================
# 14. SOURCE APPENDIX AND SIGN-OFF
# =====================================================================
doc.add_heading("14. Source appendix — every record used, with the part relied on", level=1)
table([
    ["Record document", "Document number / edition / date", "Part relied on"],
    ["Checklist_Cravenwood_High.pdf", "COMM-CK-CRV-HS-01 Rev 0 · 06/18/2025", "Cover sheet (model, kW, app ID, feeder, CEL edition); §1.3; §5.1–5.4; §6.1–6.4; §8 signatures"],
    ["Checklist_Darnwick_Elementary.pdf", "COMM-CHK-DARN-ELEM Rev 0 · 06/2025 (06/15/2025)", "Cover sheet values (model, 640 kW); §2.3; §5 stub; §6 disposition and copy-forward note; sign-off M. Halbrook AFE-1042"],
    ["Checklist_Holcott_Library.pdf", "CX-HOL-LIB-01 Rev 0 · 06/17/2025", "Cover sheet and footnote 1 (Selvix SV-720, CEL-2024-Q4 reference); §B-3; §E-1/E-2/E-4; §F disposition; §G outstanding items; sign-off"],
    ["Checklist_Lockmere_Middle.pdf", "COMM-LKM-MS-2025-06 Rev 0 · 06/18/2025", "Cover sheet (model, quantity, PXA-2024-0793, ALN-152, CEL-2025-Q2); §2 model/serials/firmware; §6 telemetry (RTU-LKM-171-04, TKT-25-04188); §7; §9 blank"],
    ["Checklist_Marden_Falls_WRF.pdf", "DER-CX-2025-0624-MFWRF Rev 1.0 · 06/24/2025", "Page 1 model and quantity rows; telemetry Pass row; witness disposition block citing ENG-PRC-014 §3; sign-off K. Ondras AFE-2231"],
    ["Checklist_Tresbay_Community_Center.pdf", "COMM-2025-TRB-01 Rev 0 · 06/18/2025", "Header (VX-140C ×4, 560 kW, PXA-2025-0061, ALN-176); telemetry Pending row; witness-test section and copy-forward basis; sign-off"],
    ["CEL-2025-Q2_Certified_Equipment_List.xlsx", "CEL-2025-Q2 · published 04/30/2025 · supersedes CEL-2024-Q4", "Front Matter (edition, supersedes, next edition, change summary); Inverters tab rows SM-215K-3P, SM-245K-3P, TE-180K, VX-140C and the absence of Arvexa/Selvix; Power Control Systems tab (no row used); Notes and Cross-References"],
    ["CEL-2024-Q4_Certified_Equipment_List.xlsx (superseded)", "CEL-2024-Q4 · 10/31/2024 · superseded 04/30/2025", "Inverters tab: Selvix SV-720 row (10/31/2024) and absence of Arvexa — cited to evidence removal only"],
    ["Witness_Test_Waiver_Procedure.pdf", "ENG-PRC-014 Rev 3 · 04/30/2025", "§1; §2; §3 and corollaries 1–5; §4.1; §4.2; §4.3"],
    ["DIS-01_Rev4_DER_Interconnection_Standard.pdf", "DIS-01 Rev 4 · effective 03/01/2024", "§3 and Table 3-1; §3.3; §5 and Table 5-1 (Category 2, notes 1 and 3); §6"],
    ["DPS-07_Rev2_Distribution_Protection_Standard.pdf", "DPS-07 Rev 2 · effective 09/15/2023", "§4.5; §5.5; §6.2 items 1–7; §6.3"],
    ["TCS-02_Telemetry_Comms_Standard.pdf", "TCS-02 Rev 1 · effective 06/01/2021", "§3; §5 (telemetry condition, no interim provision); §6"],
    ["SOC_PTO_Hold_Log.xlsx", "DER-EQP-SOC-PTOH · as of 07/14/2025", "Standing note; entries (none of the six arrays)"],
    ["Completed_Sites_Awaiting_Equipment.xlsx", "DER-EQP-COMPL Rev 3 · 07/14/2025", "Roster (no municipal batch row); column definitions; equipment lead-time note"],
    ["2025-07-14_Active_Queue_Report.xlsx / _On_Hold_Queue_Report.xlsx", "ICQ weekly exports · as of 07/14/2025", "Tested for the six application IDs and site names — no match (EX-02)"],
    ["Withdrawal_Notice_Log.xlsx", "ICQ-WNL-STANDING Rev 2025.28 · as of 07/14/2025", "Tested for notices against the six arrays — none"],
    ["2025-06-27_Backlog_Review_Directive.docx / 2025-07-01_RegAffairs_Tasking_Memo.docx", "DIR-2025-0627 Rev 1 · RA-2025-07-01 Rev 1", "08/15/2025 and 09/10/2025 milestones; §3.8 witness-test dispositions; 'tariff-defensible on the face of the file' rule"],
    ["2025-06-20_AML_Escalation_Letter.pdf", "AML-2025-0620-DER · 06/20/2025", "Batch composition (the eight named municipalities/districts, including all six sites' hosts)"],
    ["2025-07-07_APUC_Information_Request.pdf", "ERD-IR-2025-07-014 · Docket APUC-2025-ER-014 · 07/07/2025", "09/10/2025 briefing; individual-application queue accounting requirement"],
    ["DER_Program_Contact_Directory.xlsx", "as of 07/2025", "Roles and contacts (EX-07: no named witness engineer)"],
    ["Program Office case tracking", "CASE-MUNI-2025-06, opened and closed 07/14/2025", "Determination record; SI-2025-06-001 and -002; reconciliation MATCH; closure entry"],
    ["Commissioning wiki — municipal batch page", "municipal-batch-2025-06 rev 2 · 07/14/2025", "Rev 1 copy-forward disposition (withdrawn); rev 2 correction"],
], widths=[2.0, 1.75, 3.0], font=7.2)

doc.add_heading("15. Sign-off and filing", level=1)
table([
    ["Field", "Entry"],
    ["Prepared by", "DER Program Office — Commissioning Coordinator"],
    ["Determination date", "07/14/2025 (anchor date of the record)"],
    ["Reviewed by (waiver matter)", "Reserved — not reviewed or disposed of by this document; submitted to Standards Engineering (Evan Solberg) for written disposition on each of the six arrays"],
    ["Filed file name", "Municipal_Witness_Test_Package.docx (no date prefix, no version suffix)"],
    ["Filed location", "Document Store → DER Program Office → Municipal Commissioning → Municipal_Witness_Test_Package.docx; byte-identical copy filed with the batch checklists in Commissioning/Municipal/"],
    ["Companion records", "CASE-MUNI-2025-06 (case record, scheduling items, reconciliation, closure); commissioning wiki page municipal-batch-2025-06 rev 2"],
    ["Distribution", "Standards Engineering; SOC Shift Supervisor; Regulatory Affairs; Interconnection Studies; Commissioning / Field Services"],
    ["End of document", "— 15 sections, 6 arrays disposed of, 2 witness tests scheduled, 0 arrays releasable on 07/14/2025 —"],
], widths=[1.6, 5.15], font=8.2)

doc.save(OUT)
print("part 3 written", os.path.getsize(OUT))
