# Q4 log

## 2026-10-15

**Setup (20:45 UTC).**
- Read `Q4_PROMPT.md`, `sourcing/B9.md`, `B9b.md`, `B7.md`, `B8.md` §3, `B13.md` §4, the `conv.*` rows of `params/china_conversion.csv` and `ASSUMPTIONS.md`, and the lifetime and keep-share sections of `SOURCING_LEADS.md`.
- `research/Q3/` has work files but no outputs yet (run in progress). Fab output for the denominator is taken from B9/B9b for now; recheck Q3 before the handoff.
- Shell on the Mac has no network; the cloud container's proxy refuses epoch.ai, arxiv.org and sec.gov. Chrome works, so all quotes are read there (as in Q1–Q3).
- Wrote `work/BRIEF.md` (schema, grades, units, record to cite) and `work/r1..r4/ASSIGN.md`. Copied `append_cand.py` from Q3 (the `team` field dropped).

**Team.** Four Sonnet researchers (R1 vintage stock, R2 frontier-usable split, R3 retirement, R4 per-chip growth); Opus verifies.

**Interrupted and restarted (21:03 UTC).** Quinn stopped the first launch to add a second team (Q6, non-fab flows) to the prompt. The four researchers had already run for about 15 minutes: 97 candidates (R1 15, R2 32, R3 23, R4 27), kept and resumed. R4 had written a stray `research/Q4/THREAD.md`; its entry was appended to `work/THREAD.md` and the file moved to `work/r4/stray_thread_moved.md`.
- **Q6** set up in `research/Q4/Q6/` (the prompt allows writes only in `research/Q4/`): `work/BRIEF_Q6.md` (same schema and grades as Q4, plus `horizon` and `time_to_cut`), assignments for Q6-R1 (rented abroad), Q6-R2 (licensed), Q6-R3 (smuggling). Cross-team channel `research/Q4/shared/THREAD.md`; concession responses for Q5 in `shared/concessions_for_Q5.md`.
- Plan: seven Sonnet researchers run in parallel; then an Opus agent verifies Q6 while I verify Q4.

**Research round (21:05–21:31 UTC).** All seven researchers finished: Q4 R1 43, R2 51, R3 42, R4 48 candidates (184); Q6 R1 39, R2 40, R3 32 (111).
**Q6 verification (to ~22:00 UTC).** Opus agent per `Q6/work/VERIFY_Q6.md`: 93 accepted, 9 corrected, 9 rejected, 6 added. Outputs in `Q6/`.
**Q4 verification** started (Opus, this session).

**Q4 verification (22:00–23:40 UTC).** All 184 candidates checked by re-opening sources in Chrome (two tabs of my own). Epoch CSVs re-fetched and re-summed in page; filings read with in-page pdf.js (big PDFs run as background jobs and polled, after two renderer time-outs); HTML by DOM text search, output sanitised (the extension blocks some raw page text). Outcomes: 175 accepted, 7 corrected, 2 rejected (duplicates). Not re-opened, capped at C: Tencent Q2 2026 results PDF (no text in viewer), VNET 20-F (folder URL), one tender sub-sample, the second SMM price page.
- Corrections: Hygon page numbers; R1-005 generation date; R4-035 row-name format; R4-003 quote not verbatim (950: '1 PFLOPS in FP8, MXFP8, and HiF8, and 2 PFLOPS in MXFP4'); R3-026 URL (V100 families are on ecs_01_0045, not the stop-sale page); R3-028 H100 rent sits on a second SMM page; R2-051 '1.5万' not on page.
- Rejected: R2-030 (relay of R2-041), R2-042 (duplicate of R1-034/035).
- Findings that change readings: (1) IDC's China card counts are ~1.6-1.7x Epoch's bottom-up flows in 2024, H1 2025 and 2025 (Nvidia 2.2M cards in 2025 vs Epoch ~0.8M China-market Nvidia incl. smuggled). (2) The 950DT per-package BF16 (0.43-0.49 PF) and FP8 (0.80-0.92 PF) on Huawei's product pages are below the HC2025 keynote's 1 PF FP8 and below the 910C's ~0.78 PF BF16: per-package compute fell 910C -> 950. (3) CloudMatrix 'per NPU' = per 910C package (tokens/s/TFLOPS back-solves to ~1,503 TFLOPS, a package figure). (4) Alibaba/Tencent/Huawei clouds still sell P4/P40/V100 instances; stop-sale is not removal. (5) MIIT's 788 -> 2,185 EFLOPS in a year is at or above bottom-up supply; don't calibrate on MIIT.

**Consolidation (23:40 UTC on).**
- `work/scripts/V_build_claims.py`: claims.csv (184 verdicts + 7 derivations Q4-D-001..007). Two note overrides: Q4-1-041 (MIIT arithmetic restated) and Q4-3-013 (the filer is JD.com, not VNET).
- `work/scripts/V_build_stock.py`: vintage_stock.csv (34 rows plus 3 offshore stock rows) and stock totals by Monte Carlo (20,000 draws, independent triangular rows) and corner envelope; `work/stock_derivations.txt`.
- `work/scripts/V_build_tables.py`: stock_split.csv (route B by stream, from the verifier; route A from R2's owner x cluster table), retirement.csv, chip_growth.csv (R4 spec table and growth steps plus summary rows).
- Route B frontier-usable shares are verifier judgement on verified anchors (grade D), kept beside R2's top-down route.
- Changed from the drafts:
  - 2025 910C low widened to Bloomberg's ~300k.
  - Other-domestic vendors added from IDC.
  - Economic life set at 20/28/40 q (R3 had 20/26/32) because Chinese clouds still sell 9-10-year-old GPU instances (censored observations).
  - Per-chip growth split into per-package and per-die readings.
- Posted the Q4 checkpoint to shared/THREAD.md for Q6. Closed my Chrome tabs.

**Independent check (Sonnet; `work/check_report.md`).** The tables and derivations reproduce byte-for-byte. Issues: 1 high, 9 medium, 9 low. Fixed:
- **Offshore 2027Q1.** Re-derived as 1.37M (Oct 2026) + 5/12 of a year of Q6 additions = 1.49/1.64/2.34M, low cut to 1.0M for tenant attribution; graded D. Oct-2026 row now central only.
- **Smuggled inflow in the 2027Q1 step.** Was understated ~2.6x (per-quarter unit); now 0.03/0.09/0.24M.
- **Physical loss.** Now one quarter, applied before the new chips are added.
- **N_Z0 table.** Re-run and labelled as per-draw MC ratios. Small upward shifts; proposals unchanged except FU N = 10k central 7.5 -> 8.
- **IDC/Epoch ratio.** Restated on a consistent basis (~1.4-1.6); the per-card values behind the upside variant are now stated as assumptions.
- **Age fit.** Now computed (g = 0.19 best fit; 0.13-0.18 by the 2026 share): proposal 0.12/0.17/0.24 (was an unsupported 0.12).
- **A100 parity.** Wording corrected: slightly below parity vs H200, above vs H100.
- **stock_split.csv ids.** Rejected id (Q4-2-030 -> Q4-2-041) and malformed Q6 ids fixed.
- **`use_share` low end.** Now 0.3, from ChinaTalk's demand floor, stated as a floor.
- **Per-die growth.** Recomputed on the 3.5-quarter base: 0.00/0.05/0.09; total with yield 0.03/0.10/0.20.
- **Low items.** Assumption rows graded D per unit; physical-loss multiples restated, low marked as assumption; economic-life anchor wording; retirement timing now stated by vintage; N rationale wording; "two independent routes" softened; envelope vs P10-P90 labels; Cambricon 'all product lines'; 18 filings + tax rule.
- **Not changed:** composition shares are on central-row sums (stated).
