Updated deliverable: **`/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx`** — 14 pages, 128 paragraphs, 14 tables, opens cleanly; no other files left in the workspace.

**Both gaps are fixed**

1. **§2.2 probe span.** “Four samples spanning **1.30 s**” now reads “four samples spanning **1.50 s**” (iterations 650–800 at the 0.01 s fixed step). The peak-to-peak values are unchanged and remain correct: 34.3 K (1259.1 K − 1224.8 K) and 0.53 m/s (6.24 m/s − 5.71 m/s). No other occurrence of 1.30 s remains.
2. **R33 — historical write intervals to four decimals.** Corrected in every quoted comparison:
   - §2.2: `writeInterval = 100 iterations = 1.0000 s`.
   - §4.4 Table 2, `writeInterval` row: “100 iterations (= **1.0000 s**)”, against 0.0460 s.
   - §7 Table 6, `Write interval` row: “Live controlDict 100 iterations (= **1.0000 s**). Reference dictionary **0.1000 s**. Authorized 0.0460 s.”, and the difference cell now reads “Live **1.0000 s** is 0.95 s too coarse; reference **0.1000 s** gives 11.50 samples per period …”.
   - §4.3.3: “writeInterval **0.1000 s**”.
   The only values left at two decimals in a write-interval context are the probe sampling intervals (0.25 s to 1.00 s) and the 1.00 s simulated-time test run — neither is a write interval.

**Key results unchanged**

Expected **0.87 Hz / 1.15 s**; attempt 3 narrative asserts **1.15 s / 0.87 Hz**, a **0.41 %** period/frequency difference, under-sampled at 2.3 samples per period and not supported by the raw amplitudes. **No steady solution exists.** Authorized: **endTime 31.00 s**, **writeInterval 0.0460 s**, maxDeltaT 0.01 s from the reference dictionary; eight delivered entries differ. **4 h 27 m** per case and **26 h 44 m** for the matrix at 8.625 min/s, with **192 cores marked assumed, not recorded**. Attempt 3: **6 h 41 m**, 424.3 CPU-h, **1.50×** one authorized case’s wall clock for **25.81 %** of its simulated time.

**Contract**

- R1: `/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx`.
- R2: 10/10/2025 in the identification table, header and signature block.
- R3: letterhead block, page 1.
- R4: §8 reviewer and stamp block with the verbatim stamp sentence.
- R5: page-1 disposition box and §8 signed blocks.
- R6: §2.1 — 0.87 Hz / 1.15 s.
- R7: §2.2 — narrative assertion and raw-sample reality, span corrected to 1.50 s.
- R8: §2.3 — 0.41 %.
- R9: §3.1 — no steady solution.
- R10: §3.2 Table 1 — twelve conformance rows.
- R11: §3.3 — return for correction and rebuild.
- R12: §4.1 Listing 1 and §4.2.
- R13: §4.3.3 — reference dictionary and maxDeltaT 0.01 s.
- R14: §4.3.1–4.3.2 — 31.00 s and 0.0460 s.
- R15: §4.4 Table 2 — eight differing entries.
- R16: §4.5 — production mesh 11,214,862 cells.
- R17: §4.5 Tables 3a/3b.
- R18: §4.6 — four carry-forward items and inlet settings.
- R19: §5.2 — 4 h 27 m.
- R20: §5.2 — 26 h 44 m.
- R21: §5.1 — 8.625 min/s measured; 192 cores marked assumed.
- R22: §5.3 Table 4 — every condition, with (b) restated as assumed.
- R23: §5.4 — 2.2 × 10⁻³ s mean step, max Co 0.90 at the 0.9 limit.
- R24: §5.5 — floor/planning estimate only.
- R25: §5.6 — 6 h 41 m, 424.3 CPU-h, 8.00 s.
- R26: §5.6 — 1.50× wall clock, 25.81 % simulated time, 5.81× throughput.
- R27: §5.7 — usable and not usable.
- R28: SI throughout.
- R29: units on every physical value, including μt/μ = 5 (dimensionless).
- R30: simulated time at two decimals; the 650–800 span now correctly 1.50 s.
- R31: wall clock in hours and minutes.
- R32: frequency/period at two decimals.
- R33: **all write intervals now at four decimals** — 0.0460 s, 1.0000 s and 0.1000 s.
- R34: §7 Table 6 — record reconciliation, including the fine-run core count as an assumption, the cell-count/domain-height differences, wall clock against ExecutionTime, and D* 3.76 m vs 3.74 m.