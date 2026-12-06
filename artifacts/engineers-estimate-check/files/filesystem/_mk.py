# -*- coding: utf-8 -*-
import math
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
def money(v,dp=2): return "${:,.{dp}f}".format(v,dp=dp)
def num(v,dp=2): return "{:,.{dp}f}".format(v,dp=dp)

# ---------- data ----------
R={1:213.58,2:183.07,3:213.58,4:259.35,5:259.35,6:183.07,7:244.09,8:205.95,9:213.58,10:133.49,11:194.51,12:198.33,13:147.70,14:240.00}
L36=math.ceil(R[1]+R[2]+R[3]+R[4]); L48=math.ceil(R[5]+R[6]+R[7]); L60=math.ceil(sum(R[i] for i in range(8,14))+R[14])
VF=22.02
TWO=(29450+57180)/2*8.20; CY2=TWO/27; CY2r=13155
CON=[(2851.00,29450),(2852.00,32380),(2853.00,35420),(2854.00,38600),(2855.00,41910),(2856.00,45340),(2857.00,48900),(2857.91,52250),(2858.50,54480),(2859.20,57180)]
TERMS=[((a1+a2)/2*(z2-z1)) for (z1,a1),(z2,a2) in zip(CON,CON[1:])]
CF=sum(TERMS); CYC=CF/27
DIFF_CY=CY2r-CYC; DIFF_D=round(CY2r*9.75-CYC*9.75,2)
RAMP=math.ceil(15*8.20/0.06/9); APRON=math.ceil(300/9)
PATH_SY=math.ceil(293*12/9)

S2=[]
def add(i,d,cq,cu,ca,b,rq,ru,ra,dp): S2.append(dict(i=i,d=d,cq=cq,cu=cu,ca=ca,b=b,rq=rq,ru=ru,ra=ra,dp=dp))
add("2.03","30-inch RCP, Class III, in trench, complete in place (basin outlet headwall to existing 30-inch outfall stub)",None,None,0.0,
 "C-9 Detail — Outlet Control Structure: invert 2,851.00 at headwall face to 2,850.75 at existing stub (C-6, per Phase 2 as-builts), 0.25% -> 0.25/0.0025 = 100 LF",100,138.00,13800.00,"ADDED (missing from rev. 0)")
add("2.04","36-inch RCP, Class III, in trench, complete in place (S-1 to S-5, STA 0+00.00 to 8+69.58)",870,172.00,149640.00,
 "C-8 Structure Schedule STA 0+00.00-8+69.58; HGL Pipe Schedule R1-R4 = 213.58+183.07+213.58+259.35 = 869.58 -> 870 LF",L36,172.00,L36*172.00,"CONFIRMED — rounding only")
add("2.06","48-inch RCP, Class III, in trench, complete in place (S-5 to S-8, STA 8+69.58 to 15+56.09)",687,258.00,177246.00,
 "C-8 profile; HGL R5-R7 = 259.35+183.07+244.09 = 686.51 -> 687 LF",L48,258.00,L48*258.00,"CONFIRMED — rounding only")
add("2.08","60-inch RCP, Class III, in trench, complete in place (S-8 to S-14 and Line B R14 to basin inflow S-15)",1334,372.00,496248.00,
 "C-8 STA 15+56.09-26+49.65 = 1,093.56 (R8-R13) + Line B R14 240.00 = 1,333.56 -> 1,334 LF",L60,372.00,L60*372.00,"CONFIRMED — rounding only")
add("2.30","Catch basin, Type A, standard curb inlet, depth <= 6 ft (plans: Type G, 8-ft opening, SD-305)",12,4850.00,58200.00,
 "C-8 Design Notes: 'Curb inlets are Type G with 8-foot opening per SD-305'. C-8 Structure Schedule: 9 inlets on Line A, stations given, rim-to-invert-in depths 7.55-15.09 ft (S-2 7.55, S-3 8.11, S-5 9.65, S-9 12.57, S-13 15.09); SD-INL-4, -6, -13 located by station on C-4/C-5/C-7. Only 9 of the 12 carried inlets are shown on Line A",
 12,4850.00,58200.00,"FLAGGED — no Type G item; carried amount remains")
add("2.34","Drop inlet, area drain",2,3900.00,7800.00,"C-4/C-5/C-7 area-drain callouts (SD-INL-4, -6, -13); no dimension or stationing for these pay quantities",2,3900.00,7800.00,"CONFIRMED — carried quantity stands")
add("2.35\u21922.36","Storm drain manhole, 60-inch dia., depth <= 10 ft (rev. 0 carried 2.35, 48-inch dia., <= 8 ft)",14,6400.00,89600.00,
 "C-8 note 'All manholes are 5-foot inside diameter'; 10 manholes S-1, S-2, S-4, S-6, S-7, S-8, S-10, S-11, S-12, S-14; rim-to-invert-out 7.00-15.74 ft (C-8 Structure Schedule)",
 10,8750.00,87500.00,"CHANGED — 14 -> 10 EA and $6,400 -> $8,750")
add("2.38","Storm drain manhole additional depth beyond schedule, per foot (added line)",None,None,0.0,
 "C-8 rim / invert-out depths over 10 ft: S-6 0.71 + S-7 1.29 + S-8 2.08 + S-10 3.49 + S-11 4.03 + S-12 4.68 + S-14 5.74 = 22.02 VF",VF,685.00,round(VF*685,2),"ADDED (consequential to 2.36)")
add("2.39","Junction structure, cast-in-place, sized per plan",60,1150.00,69000.00,"C-8 junction manholes S-2,4,6,7,8,10,11,12,14; no size/dimension for a junction structure pay item",60,1150.00,69000.00,"CONFIRMED — carried quantity stands")
add("2.40","Headwall, cast-in-place, up to 48-inch pipe",2,5400.00,10800.00,
 "No separate cast-in-place <= 48-inch headwall is shown: S-1 is the 5-ft manhole / headwall-cleanout already carried once under 2.36 (its 36-inch outlet is the 2.36 structure's own entrance); the C-9 4' x 4' outlet headwall is inside the 2.45 lump sum; S-15's 60-inch headwall is 2.41",
 0,5400.00,0.00,"CHANGED — 2 -> 0 EA (S-1 counted once, at 2.36)")
add("2.41","Headwall, cast-in-place, 54-inch through 72-inch pipe (basin inflow structure S-15, 60-inch)",None,None,0.0,
 "C-8 line note 'the outfall reach to basin inflow structure S-15 (shown on Sheet C-6)'; HGL Summary S-15 rim 2,859.20; HGL Inputs 'Outfall structure S-15'; 60-inch pipe, invert 2,852.50",
 1,8200.00,8200.00,"ADDED — S-15 not carried; 60-inch headwall is 2.41, not 2.40")
add("2.42","Riprap, D50 = 12 inches, on filter fabric",500,86.00,43000.00,
 "C-6 note 'Rip-rap protection at outfall pipe invert and at emergency spillway discharge point per SD-402' — no quantity dimensioned. Retained in full as outfall-invert protection; the spillway element is measured at 2.43",
 500,86.00,43000.00,"CONFIRMED — carried quantity stands")
add("2.43","Grouted riprap, D50 = 18 inches (emergency spillway discharge point, C-6 note / C-9 weir detail)",None,None,0.0,
 "C-9 Detail — Emergency Spillway (Weir): downstream apron 15' x 20' grouted rip-rap, D50 = 12 in = 300 sf = 33.3 -> 34 SY",34,128.00,4352.00,"ADDED (missing from rev. 0)")
add("2.44","Detention basin excavation, unclassified material (plans: basin bottom to top of berm)",10000,9.75,97500.00,
 "C-6: footprint 293' x 195' at top of berm, bottom 2,851.00, TOB 2,859.20 = 8.20 ft; C-9 Storage Summary 29,450 sf bottom / 57,180 sf TOB -> (29,450+57,180)/2 x 8.20 = 355,183 cf = 13,155 CY",
 13155,9.75,128261.25,"CHANGED — 10,000 -> 13,155 CY")
add("2.45","Detention basin outlet structure, per plan (4' x 4' RC headwall, orifice plate, trash rack — C-9)",1,28000.00,28000.00,
 "C-9 Detail — Outlet Control Structure and Orifice Plate; schedule 2.45 is 'Actual, >= $18,000'",1,28000.00,28000.00,"CONFIRMED — 'Actual'; carried amount stands")
add("2.46","Detention basin fencing, 6-ft chain link with 3-strand barbed",1400,34.00,47600.00,"C-6/C-9 basin perimeter; no fence length dimensioned",1400,34.00,47600.00,"CONFIRMED — carried quantity stands")
add("2.47","Access ramp, 4-inch AC over 6-inch aggregate base (maintenance access ramp)",None,None,0.0,
 "C-9 Detail — Access Ramp: 15' wide at 6%; 8.20/0.06 = 136.67 LF; 15 x 136.67 = 2,050 sf = 227.8 -> 228 SY",228,32.00,7296.00,"ADDED (missing from rev. 0)")
add("2.99","Field connections to Phase 2 storm outfall structure and adjustments, allowance",1,2300.00,2300.00,
 "C-8 note: expose Phase 2 stub at Sta. 3+60 on Chuckwalla Way and verify invert before the Line B tie-in at S-14; no plan quantity",1,2300.00,2300.00,"CONFIRMED — carried quantity stands")

CAR_S2=sum(x['ca'] for x in S2); REV_S2=round(sum(x['ra'] for x in S2),2)
assert abs(CAR_S2-1276934.00)<0.005, CAR_S2
CAR_T=4856565.75; OTHER=CAR_T-1276934.00; REV_T=round(OTHER+REV_S2,2); ALLOW=500000.0
TOT=round(REV_T+ALLOW,2); BOND=int(math.ceil(TOT/1000)*1000); BOND0=int(math.ceil((CAR_T+ALLOW)/1000)*1000)
assert BOND0==5357000
D_S2=round(REV_S2-1276934.00,2); D_T=round(REV_T-CAR_T,2); D_B=BOND-BOND0
MOVERS=[x for x in S2 if abs(x['ra']-x['ca'])>0.004]
