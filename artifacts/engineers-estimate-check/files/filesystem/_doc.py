def shade(c,h):
    p=c._tc.get_or_add_tcPr(); s=OxmlElement('w:shd'); s.set(qn('w:val'),'clear'); s.set(qn('w:color'),'auto'); s.set(qn('w:fill'),h); p.append(s)
def ct(c,t,sz=8,b=False,al=None,it=False):
    c.text=""; p=c.paragraphs[0]; p.paragraph_format.space_before=Pt(1); p.paragraph_format.space_after=Pt(1)
    if al: p.alignment=al
    for i,l in enumerate(str(t).split("\n")):
        r=p.add_run(("\n" if i else "")+l); r.font.size=Pt(sz); r.bold=b; r.italic=it; r.font.name="Arial"
def tbl(doc,h,rows,w,sz=7.5,hz=7.5,al=None):
    t=doc.add_table(rows=1,cols=len(h)); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False
    for i,x in enumerate(h):
        c=t.rows[0].cells[i]; ct(c,x,hz,True,WD_ALIGN_PARAGRAPH.CENTER); shade(c,'D9D9D9')
    for r in rows:
        cs=t.add_row().cells
        for i,v in enumerate(r):
            a=None
            if al and al[i]=='R': a=WD_ALIGN_PARAGRAPH.RIGHT
            elif al and al[i]=='C': a=WD_ALIGN_PARAGRAPH.CENTER
            ct(cs[i],v,sz,al=a)
    for row in t.rows:
        for i,x in enumerate(w): row.cells[i].width=Inches(x)
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
    th=OxmlElement('w:tblHeader'); th.set(qn('w:val'),'true'); t.rows[0]._tr.get_or_add_trPr().append(th)
    return t
def para(doc,t,sz=10,b=False,it=False,sa=6):
    p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(sa)
    r=p.add_run(t); r.font.size=Pt(sz); r.bold=b; r.italic=it; r.font.name="Arial"
def hd(doc,t,sz=11):
    p=doc.add_paragraph(); p.paragraph_format.space_before=Pt(10); p.paragraph_format.space_after=Pt(4); p.paragraph_format.keep_with_next=True
    r=p.add_run(t); r.bold=True; r.font.size=Pt(sz); r.font.name="Arial"
def bl(doc,items,sz=9.5):
    for it in items:
        p=doc.add_paragraph(style='List Bullet'); p.paragraph_format.space_after=Pt(2)
        r=p.add_run(it); r.font.size=Pt(sz); r.font.name="Arial"
def rule(doc):
    p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(4)
    pr=p._p.get_or_add_pPr(); bd=OxmlElement('w:pBdr'); bt=OxmlElement('w:bottom')
    bt.set(qn('w:val'),'single'); bt.set(qn('w:sz'),'8'); bt.set(qn('w:space'),'1'); bt.set(qn('w:color'),'000000')
    bd.append(bt); pr.append(bd)

doc=Document(); doc.styles['Normal'].font.name='Arial'; doc.styles['Normal'].font.size=Pt(10)
s0=doc.sections[0]; s0.page_width=Inches(8.5); s0.page_height=Inches(11)
s0.left_margin=s0.right_margin=Inches(0.8); s0.top_margin=Inches(0.7); s0.bottom_margin=Inches(0.7)
para(doc,"SUNDIAL ENGINEERING & SURVEY",13,True,sa=0)
para(doc,"4720 South Rainbow Boulevard, Suite 210  ·  Las Vegas, Nevada 89103  ·  (702) 555-0142  ·  NV COA #C-3874",8.5,sa=2)
rule(doc); para(doc,"MEMORANDUM",16,True,sa=8)
for k,v in [("TO:","Callaway Land Partners — c/o Garrett Nokes, Vice President, Land Development\n8880 W. Sunset Road, Suite 400, Las Vegas, Nevada 89148"),
            ("FROM:","Max Braddock, Project Manager, Sundial Engineering & Survey"),
            ("CC:","Jonathan R. Kessler, PE — Principal-in-Charge and Engineer of Record, Nevada P.E. License No. 14203"),
            ("DATE:","October 31, 2026  (10/31/2026)"),
            ("JOB:","2201-03 — Desert Sage Ranch Phase 3 (IP-26-100288 / FM-26-100290), APN 177-27-201-001"),
            ("SUBJECT:","Section 2 (Storm Drain and Detention) reconciled to Sheets C-6, C-8 and C-9 — corrected Section 2 subtotal, line-by-line changes, and revised Phase 3 performance-bond amount"),
            ("STATUS:","FOR SIGNATURE — issued under Mr. Braddock's signature; the bond figure goes to the surety broker only after signature and after the Section 2 correction is re-sealed in estimate revision 1 (see §10).")]:
    t=doc.add_table(rows=1,cols=2); t.autofit=False
    ct(t.rows[0].cells[0],k,9,True); ct(t.rows[0].cells[1],v,9)
    t.rows[0].cells[0].width=Inches(0.95); t.rows[0].cells[1].width=Inches(5.95)
rule(doc)

hd(doc,"1.  Purpose and scope")
para(doc,"Garrett asked that nothing leave for the surety broker until Section 2 of the Phase 3 Engineer's Estimate had been checked against what the drainage sheets actually show. This memorandum reports that check. The scope is deliberately limited:")
bl(doc,["Scope: Section 2 only — Storm Drain and Detention — every item carried at estimate revision 0 (dated 10/10/2026), items 2.03 through 2.99, plus any work shown on the drainage sheets that the estimate does not carry.",
 "Not re-examined: Sections 1 and 3 through 8 and the Section 9 allowances, carried into the revised total unchanged. One adjacent finding outside Section 2 is reported at §8.3 and is not added to the subtotal.",
 "Sources: DSR_Ph3_Engineers_Estimate.xlsx, Sheet 'Estimate', revision 0 dated 10/10/2026; DSR_Ph3_Improvement_Plans_C1-C9.pdf, Sheets C-6 (Grading and Drainage — Southwest Quadrant, Detention Basin), C-8 (Storm Drain Plan and Profile, North Boundary Alignment) and C-9 (Detention Basin Details, Cross-Sections and Weir Details), first submittal 08/21/2026; DSR_Ph3_StormDrain_HGL.xlsx, tabs 'Pipe Schedule', 'HGL Summary' and 'Inputs', 07/2026; and the Clark County Uniform Unit Cost Schedule for Bonding of Subdivision Improvements effective 01/01/2026, including Addendum No. 1 (effective 03/01/2026).",
 "Rounding: pipe lengths to the next whole foot as instructed; line-item extensions quantity x unit price to the cent; unit prices exactly as published; final bonded amount rounded up to the next $1,000 per Schedule §12.02."])

hd(doc,"2.  Conclusion")
tbl(doc,["Measure","Basis","Estimate rev. 0 (10/10/2026)","Corrected (this memo)","Change"],[
 ("Section 2 — Storm Drain and Detention","Section 2 Subtotal (estimate)",money(1276934.00),money(REV_S2),"+%s"%money(D_S2)),
 ("Construction Subtotal (Sections 1-8)","Sections 1 and 3-8 unchanged; Section 2 corrected",money(CAR_T),money(REV_T),"+%s"%money(D_T)),
 ("Section 9 allowances (agreed lump sums under Add. No. 1 item 11.05)","Mobilization/bonds/insurance $350,000 + contingency $150,000",money(ALLOW),money(ALLOW),money(0)),
 ("Total before rounding","Construction subtotal + allowances",money(CAR_T+ALLOW),money(TOT),"+%s"%money(TOT-(CAR_T+ALLOW))),
 ("PHASE 3 PERFORMANCE BOND (rounded up to next $1,000, §12.02)","Governing bond figure",money(BOND0,0),money(BOND,0),"+%s"%money(D_B,0))],
 [2.05,1.95,1.05,1.05,0.8],8,8,['L','L','R','R','R'])
para(doc,"")
para(doc,"Corrected Section 2 subtotal: %s (from %s, an increase of %s). Revised Phase 3 performance bond: %s (from %s, an increase of %s). Eight lines move, each listed once: (1) item 2.03 30-inch outlet added; (2) item 2.36 manholes 14 EA @ $6,400 -> 10 EA @ $8,750; (3) new item 2.38 additional manhole depth; (4) item 2.40 headwalls 2 -> 0 EA; (5) new item 2.41 the S-15 60-inch basin inflow headwall; (6) new item 2.43 spillway discharge protection; (7) item 2.44 basin excavation 10,000 -> 13,155 CY; (8) new item 2.47 access ramp."%(money(REV_S2),money(1276934.00),money(D_S2),money(BOND,0),money(BOND0,0),money(D_B,0)),9.5)
