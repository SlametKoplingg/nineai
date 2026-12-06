All nine items are fixed and re-rendered.

## Fixes

**1. T1 S‑1 now matches the memo, L‑2 and its own formula.** Row relabelled "Collector measured per side (590 lf each side: 30 per side, 60 for the segment) instead of the County's single continuous 1,180 lf frontage (59)"; **E22 = 2×30 − 59 = +1**; note reads "30 per side and 30 + 30 = 60 for the segment … requirement becomes 209 (+1 tree) and the deficit 151". S‑2 note also corrected (212 / deficit 154). Cached values confirm E22 = 1, E23 = 4.

**2. Shade exhibit recomputed from the species counts and diameters.** Windmill **46,288**, collector **21,287**, Rainbow **7,716**, total **75,291** sf (also equals 68×254.47 + 74×380.13 + 66×452.39); ratio 75,291/88,320 = **85%**.

**3. False density column removed.** The L‑1 shrub/accent basis column and the L‑2 streetscape basis column now read "symbols taken off Sheet L‑2 (Section B / Section C), L‑3 and L‑4 — direct count, no density conversion", with no per‑sf claims left anywhere (grep: 0).

**4. Matrix L‑1 and L‑2 rewritten in the future/conditional.** L‑1: "**will be sealed and dated 11/30/2026** … as at 10/31/2026 the sheets are unsigned". L‑2: classification "**per Callaway's 11/07/2026 election — (a) … or (b) …**; the Rev 1 sheets are issued with a single bracketed placeholder to be finalised on that election."

**5. Red-line set carries one schedule.** The superseded L‑1 entry is headed "**[SUPERSEDED — see 'content completed in Rev 1 on 10/31/2026', p. 3; the Rev 1 quantities are LEU 269 / DAS 76 / HES 195 / ENC 216 / MUH 74 / YUC 38 / AGE 8 / SAS 0]**".

**6. Irrigation worksheet HZ‑3 now reproduces.** Lines shown to three decimals — **1.277 + 0.037 + 0.061 = 1.375** (subtotal), reported as 1.37 on the hydrozone line, water budget and memo, with an explicit caveat matching the TOTAL row and the exact aggregate 1.3749.

**7. Memo §5 row restated.** Basis is now "NRS 278.360 as quoted verbatim in the TM‑22‑500041 approval letter dated 03/14/2022 … applied to the 12/23/2024 recording; operative document confirmed by Marchetti, 10/16/2026. The 12/30/2024 letter is cited only for the extension proviso." — as T2 row #10 already had it.

**8. One design, not two wordings.** L‑1 carries a single bracketed placeholder — "[CLASSIFICATION TO BE INSERTED ON THE 11/07/2026 ELECTION — one wording only …]" — with the (b) paragraph removed; L‑3's exhibit cell reads "[TO BE FINALISED 11/07/2026 — (a) … or (b) …]", and the narrative no longer asserts installed amenities: it states none exist in Rev 0, in any approved plan or in the estimate ("0 sf"), and that the boundary, amenity schedule and safety surface are added only if (a) is elected.

**9a. TAB wording corrected** — "the 11/18 TAB application-submittal deadline passed on 10/28 (the agenda for that meeting posts 11/08) and the 12/16 deadline is 11/25". **9b. Workbook recalculated and re-saved through LibreOffice** so cached results are stored: T1 4,160 / 208 / 58 / 150 with five PASS assertions, T3 totals 1.3749 / 4.2077 and PASS checks, T4 5,357,000 → 5,432,000 / +75,000 with three PASS checks, T5 dates 12/23/2026, 12/29/2026, −6, 18 — formulas retained (=SUM(D9:D11), =ROUNDUP(C21/1000,0)*1000).

## Deliverables (all in `output/`, unchanged set)
Memo (3 pp, docx+pdf) · reconciliation workbook (6 tabs, cached results) · instruction set (3 pp) · clean Rev 1 sheets (11 pp) · red-lined set (3 pp) · annotated matrix · irrigation worksheet Rev 1 · water budget Rev 1 · estimate Rev 1 (unsealed, flagged) · transmittal draft for 11/30 execution.

## Contract
- **R1** — Revision carried in the sheets: legend, Details 1–8 (incl. root barrier), tabulation, shrub takeoff by direct count, tree plot schedule, dimensioned sections, shade exhibit (clean PDF pp. 1–11).
- **R2** — 4,160 lf / 208 required / 58 shown / 150 deficit, sheets L‑1, L‑2, L‑3 revised, L‑4 unchanged (memo §2; T1 with cached 208/58/150).
- **R3** — Tracker rows 9–14, Milestones, B‑01, Outstanding Items 1/3/4/9 (T6; memo §4–§6).
- **R4** — Explicit verdict: cannot commit on this revision as framed (memo §1).
- **R5** — Seven ordered items with owner, date, consequence (memo §4), authority date now 11/03.
- **R6** — Transmittal marked IP‑26‑100288 / FM‑26‑100290, explicitly a draft for execution with the four components.
- **R7/R8** — One memo, to Callaway, unsigned signature line, October 31, 2026.
- **R9/R10** — Everything under `output/`; nothing else in the workspace touched.
- **R11** — Disposition of all three directions, including the TAB point corrected (memo §3).
- **R12** — Each dependent value reconciled to the documents that state it, with governing value and delta: memo §6 and T2 (15 rows); the presentation-deadline row now cites 03/14/2022 + 12/23/2024 for the date, 12/30/2024 only for the extension proviso, Marchetti 10/16/2026 as the operative-document confirmation.