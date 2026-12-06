# Case record — CASE-MUNI-2025-06

**Title:** Municipal batch 2025-06 - witness-test scope and scheduling  
**Owner:** DER Program Office - Commissioning Coordinator  
**Opened:** 2025-07-14 09:05:03Z  
**Anchor date:** 07/14/2025  
**Status:** CLOSED  
**Reconciliation:** MATCH  
**Closed:** 2025-07-14 09:05:34Z by DER Program Office - Commissioning Coordinator (Standards Engineering notified)

## 1. Batch determination recorded on the case

| Array | Application ref | kW | Installed model | Carriage | CEL-2025-Q2 row | In scope | Witness test | SOC releasable now |
|---|---|---|---|---|---|---|---|---|
| Cravenwood High School Array | PXA-2024-0779 | 860 | Solmery Power SM-215K-3P | carried | Inverters tab - Solmery Power | SM-215K-3P | 215 | UL 1741-SB | 11/18/2024 | yes | not required by package | no — Standards Engineering disposition pending (ENG-PRC-014 4.3) + telemetry not live (TCS-02 5) |
| Darnwick Elementary School Array | DARN-ELEM-BATCH-2025-06 (derived) | 640 | Arvexa PV-750 | not carried | No row in CEL-2025-Q2 Inverters or Power Control Systems tabs; no row in CEL-2024-Q4 either | yes | required | no — No carriage - witness test required (ENG-PRC-014 3) + telemetry not live (TCS-02 5) |
| Holcott Public Library Array | HOL-LIB-BATCH-2025-06 (derived) | 510 | Selvix SV-720 | not carried | No row in CEL-2025-Q2; carried only on superseded CEL-2024-Q4 (Inverters: Selvix SV-720 | SV-720 | 720 | UL 1741-SB | 10/31/2024) and removed at the 04/30/2025 republication | yes | required | no — No carriage - witness test required (ENG-PRC-014 3) + telemetry not live (TCS-02 5) |
| Lockmere Middle School Array | PXA-2024-0793 | 720 | Torvane Electric TE-180K (4 x 180 kW) | carried | Inverters tab - Torvane Electric | TE-180K | 180 | UL 1741-SB | 12/09/2024 | yes | not required by package | no — Standards Engineering disposition pending (ENG-PRC-014 4.3); telemetry closed (TCS-02 5 satisfied 06/17/2025) |
| Marden Falls Water Reclamation Facility Array | MFWRF-BATCH-2025-06 (derived) | 980 | Solmery Power SM-245K-3P (4 x 245 kW) | carried | Inverters tab - Solmery Power | SM-245K-3P | 245 | UL 1741-SB | 01/27/2025 | yes | not required by package | no — Standards Engineering disposition pending (ENG-PRC-014 4.3); telemetry closed (TCS-02 5 satisfied) |
| Tresbay Community Center Array | PXA-2025-0061 | 560 | Vexlar Energy VX-140C (4 x 140 kW) | carried | Inverters tab - Vexlar Energy | VX-140C | 140 | UL 1741-SB | 09/16/2024 | yes | not required by package | no — Standards Engineering disposition pending (ENG-PRC-014 4.3) + telemetry not live (TCS-02 5) |

**SOC release list:** EMPTY (zero entries). No array on the batch may be asked of the SOC for release on the record as it stands at 07/14/2025; zero entries. Nearest-to-release (carried and telemetry-closed, awaiting only the Standards Engineering signature) are Lockmere Middle and Marden Falls WRF.

**Waiver disposition:** RESERVED to Standards Engineering - not made by this case or by the package

**Package document:** Municipal_Witness_Test_Package.docx — Document Store / DER Program Office / Municipal Commissioning (copy filed with the batch checklists in Commissioning/Municipal)

## 2. Scheduling items standing on the case

### SI-2025-06-001 — Darnwick Elementary School Array

- **application id:** DARN-ELEM-BATCH-2025-06 (derived; application ID not stated on checklist)
- **feeder:** not stated on checklist
- **installed model:** Arvexa PV-750
- **cel result:** NOT CARRIED - no row in CEL-2025-Q2 Inverters or Power Control Systems tabs; no row in CEL-2024-Q4 either
- **cel reference:** CEL-2025-Q2 Inverters tab (34 rows) and Power Control Systems tab (6 rows) - no Arvexa entry; CEL-2024-Q4 Inverters tab - no Arvexa entry
- **required tests:** IEEE 1547.1 protective-function trip tests (27/59, 81U/81O, 25, 32 where fitted); anti-islanding per DPS-07 Rev 2 4.5 and DIS-01 Rev 4 Table 5-1; ride-through verification to approved Category II settings sheet; DPS-07 6.2 site acceptance items 1-7; on-site model/serial/firmware verification against corrected checklist
- **outstanding prerequisites:** checklist marked 'witness test required'; corrected checklist stating application ID; test plan; instrument list with calibration certificates; personnel qualifications; approved settings sheet and ride-through profile; manufacturer certificate of conformance / factory test report for Arvexa PV-750 (no CEL listing to rely on); as-built single-line and equipment schedule; owner/site access authorisation
- **responsible for next action:** DER Program Office (Commissioning Coordinator) - schedule with Darnwick CSD facilities (612) 555-0621; witness engineer S. Rennick
- **target witness window:** witness test on site by 08/08/2025 to support the 08/15/2025 League response; PTO not before 09/10/2025
- **package reference:** Municipal_Witness_Test_Package.docx (Document Store / DER Program Office / Municipal Commissioning)
- **status:** open
- **logged utc:** 2025-07-14 09:05:18Z

### SI-2025-06-002 — Holcott Public Library Array

- **application id:** HOL-LIB-BATCH-2025-06 (derived; application ID not stated on checklist)
- **feeder:** utility secondary, service transformer T-4; feeder not stated
- **installed model:** Selvix SV-720
- **cel result:** NOT CARRIED - no Selvix row in CEL-2025-Q2; listed only on superseded CEL-2024-Q4 and removed at the 04/30/2025 republication
- **cel reference:** CEL-2025-Q2 Inverters tab - no Selvix entry (SV-720 among the two models removed); CEL-2024-Q4 Inverters tab - Selvix SV-720 | SV-720 | 720 | UL 1741-SB | 10/31/2024 (superseded, not an eligibility basis per ENG-PRC-014 4.1)
- **required tests:** IEEE 1547.1 protective-function trip tests (27/59, 81U/81O, 25, 32 where fitted); anti-islanding per DPS-07 Rev 2 4.5; ride-through verification to approved Category II settings sheet per DIS-01 Rev 4 Table 5-1; DPS-07 6.2 site acceptance items 1-7; on-site model/serial/firmware verification
- **outstanding prerequisites:** checklist marked 'witness test required'; corrected checklist replacing the CEL-2024-Q4 footnote with a current-edition determination; test plan; instrument list with calibration certificates; personnel qualifications; approved settings sheet and ride-through profile; manufacturer certificate of conformance / factory test report for Selvix SV-720; as-built single-line and equipment schedule; owner/site access authorisation
- **responsible for next action:** DER Program Office (Commissioning Coordinator) - schedule with Town of Holcott facilities contact (not on file; obtain from CX-HOL-LIB-01 owner Field Services); witness engineer S. Rennick
- **target witness window:** witness test on site by 08/08/2025 to support the 08/15/2025 League response; PTO not before 09/10/2025
- **package reference:** Municipal_Witness_Test_Package.docx (Document Store / DER Program Office / Municipal Commissioning)
- **status:** open
- **logged utc:** 2025-07-14 09:05:18Z

## 3. Reconciliation and closure

- Package not-carried set: DARN-ELEM-BATCH-2025-06, HOL-LIB-BATCH-2025-06 (count 2)
- Open scheduling items standing: DARN-ELEM-BATCH-2025-06, HOL-LIB-BATCH-2025-06 (count 2)
- Result: **MATCH** at 2025-07-14 09:05:34Z
- Closed: 2025-07-14 09:05:34Z by DER Program Office - Commissioning Coordinator (Standards Engineering notified)
- Basis: Package not-carried set (2: Darnwick, Holcott) = open scheduling items standing on the case (2: SI-2025-06-001, SI-2025-06-002). Closure is administrative to the scheduling package; waiver disposition remains open with Standards Engineering.
- Scheduling items standing at closure: SI-2025-06-001, SI-2025-06-002

_Audit trail: events.log (append-only). System state: case_tracking.json. Tool: casetrack.py._