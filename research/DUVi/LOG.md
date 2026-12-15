# Track B log (CTS reproduction)

The three members' logs, merged by the lead; each member wrote its own (LOG_DUVi-R1.md, LOG_DUVi-R2.md, LOG_DUVi-V.md, kept).

## LOG_DUVi-R1


- Read the brief, COMMON.md, DUVi_PROMPT.md and the report text (Appendices C-F, executive summary, sections 5-9). The forecast the reviewer calls "Appendix E" is Appendix F (pp.108-121); Appendix E is the installed base (pp.87-107).
- Step 1: `cts_derivations.py` (which of our derivations read CTS-sourced evidence; three tiers) and `build_assumptions.py` (68 rows, every quote checked against its page of the text) wrote `cts_derivations.csv` and `assumptions.csv`.
- Step 2: `cts_reimpl.py` re-implements Appendix D (reproduces all 20 table rows within 4%, independent inputs, no fitting) and Appendix F's Physical-ceiling arithmetic (medians within 4% after fitting two unstated things: H100-eq per 910C-equivalent = 0.613 against 0.809 stated, and a smoothstep ramp). Spreads are not reproduced; Table 45 totals equal sums of quantiles; Table 47 Diminished/Acceleration and the Mobilization/Baseline allocation paths do not follow from the text. Output `cts_reimpl_out.csv`; findings in `reproduction.md`. The seed is fixed; the run takes about a minute.
- Step 5: `appendixE_audit.md`, 24 rows against the evidence table: 7 supported, 8 contradicted (one of them an internal-consistency row), 9 unsupported; structure comparison at the end.
- Independence: `cts_derivations.csv` finds 63 derivations that read CTS evidence (27 direct, 32 relayed, 4 by reason text), not the 37 the brief expects; the brief's count probably uses the strict reading. Every row of assumptions.csv where our parameter measures the same quantity as theirs derives from CTS.
- No model runs, no changes to params/, derivations or evidence.
- Verification fixes (DUVi-V): F08 page 113 and 64 a year; reproduction.md 4.1%/2.4%, 99.3%, Table 47 2027 vs 2028, p.108 headline is a sum of quantiles, Shapley note, A-12 unit; audit now 5 supported / 7 contradicted / 12 unsupported (A-05, A-07, A-12 to unsupported; P2S-002, P2A-019, Q7-A-084 dropped); the prompt's 37 = reason text containing CTS, 63 is the right reading, 7 more by evidence chains.

## LOG_DUVi-R2

- Read brief, COMMON, prompt, report Appendices D and F; model outcome measures (phase2, bchina, china). Found the model normalised (conv.* = 1): throughput/yield inputs have no counterpart; absolute level only via conv.output_mh100e_q.
- Took R1's assumptions.csv (commit 6d3c7f6). Built cts_assumptions.yaml (build_cts_overlay.py), decomp.py (harness; batch vs per-draw check: difference 0 on four configurations), shapley.py.
- First run calibrated the starting output without the within-2027 growth (F_base 153 vs 93); corrected the unit (spread over the four quarters), reran everything. First-run numbers are not reported.
- Ran 256 configurations x 1,000 draws (4 workers, about 2.5 minutes), the residual probe (5 settings), Shapley (median, mean, per draw). Wrote measure_mapping.md and decomposition_note.md.
- Lead note on 7 further CTS-dependent parameters: none is set at theirs; flagged in measure_mapping.md.
- Verifier fixes: residual diagnosis rewritten, probe2 (their old rules) run and registered, PERF/NONFAB/independence/censoring text, seeds filled.

## LOG_DUVi-V


- 2026-10-22, pass 1 (R1's work, duvi-r1 at 9ba0635). Read V.md, COMMON.md, DUVi_PROMPT.md and R1.md.
  - Extracted every PDF page with pdftotext (raw and layout) and read the table pages as images (pp.83, 91, 116).
  - Checked all 68 rows of assumptions.csv against their pages, and our side against params/, derivations.csv and evidence.csv.
  - Found where the prompt's 37 comes from (reason text naming CTS).
  - Re-ran cts_reimpl.py from a scratch copy (byte-identical output) and checked every claim of reproduction.md against it and the PDF.
  - Checked each audit verdict against its cited evidence rows.
  - Why: the brief asks for an adversarial check before R2 builds on R1's files.
  - Wrote verify_r1.py (the checks, re-runnable) and verification_R1.md (the table).
  - Result: the extraction holds (2 small fixes), the 37 is the reason-text count, the reproduction holds (a new finding on the p.108 headline), and the audit becomes 5 / 7 / 12 (from 7 / 8 / 9).
- 2026-10-22, pass 2 (R2's work, duvi-r2 at 15fa86a).
  - Runs:
    - Checked both comparison runs' registration (hashes, params table, overlay inside config.yaml).
    - Rebuilt all 256 resolved configs.
    - Re-ran four configurations and the five probes from R2's committed harness: outputs bit for bit identical.
  - Shapley: recomputed over all 8! orders (agrees to CSV rounding; efficiency 5e-11).
  - Report's figures: re-read Table 45's counterparts and checked them against the report's own sum-of-quantiles convention and an independent-components bound.
  - Overlay: checked against assumptions.csv (d898e32) and the PDF, and checked its CTS dependence.
  - Why: the brief's pass 2.
  - Wrote verify_r2.py and verification_R2.md.
  - Result:
    - Runs, Shapley values and the report's figures (33 / 93 / 0.355 / 54.8) confirmed.
    - The absolute comparisons are circular through the unit; the ratio and the delay are not.
    - R2's residual diagnosis is unsupported: removing the lag moves away from the report; the F_base residual matches the report's own Baseline inconsistency.
    - "All theirs" keeps three structures of ours (the import pipeline, the idle pool, ai_inflow own); the pipeline's t=0 fill may count late-2026 imports twice.
    - litho.M0 is set at their value without the flag.

## After phase 8b (servicing block rerun)

- 2026-10-22. Read SUMMARY, decomposition_note, measure_mapping, decomp.py, model/reach.py, model/cert.py, docs/phase8b/readings/SVC.md.
  The 8b prompt file docs/prompts/TOY_MODEL_PHASE8B_Q8.md is not in the tree; SVC.md and reach.py were the source.
- decomp.py: it read configs/toy.yaml's model block, so at 95b8497 "ours" already ran phase 8b's switches. Added `--rules`:
  - current (the default);
  - 8b (the three switches named: service_reach q8, cert_scenario C-B-fast, import_backlog once);
  - phase8 (svc_old, cert_legacy, fix046_old).
- decomp.py: also added `--service-ours cb` (a sensitivity: the SERVICE block's ours reads the 3(c)(3) column through imposed:NL) and a
  `replay` command.
- shapley.py: added `--tag`, so the 8b files sit beside phase 8's (decomposition_8b*.csv, decomposition_8b_cb*.csv). Phase 8's files
  are unchanged.
- Replay (`decomp.py replay --draws 1000`, 30 s): phase 8's rules reproduce duvi-r2's config_summary.csv (the p50s and means of five
  outcomes) on five configurations, largest difference 3.4e-4. duvi-r2's per-draw outputs are no longer on disk, so the check is
  against its summaries.
- Runs: 256 configurations x 1,000 draws, 4 workers, about 3 min each:
  - runs/duvi-8b-decomp-1000 (`decomp.py run --rules 8b ...`);
  - runs/duvi-8b-decomp-1000-cb (`... --service-ours cb`).
  - Both are registered with role comparison. The seeds column reads {} because config.yaml keeps the seed at top level; the seed is
    1, as in duvi-r2.
- Attribution (scratch, one switch at a time on phase 8's rules, five corner configurations): the q8 reach alone moves the servicing
  block; import_backlog once moves only all-theirs (ratio 0.289 -> 0.267); cert_scenario moves nothing (the stylised ban has no
  leak:NL, so the certification switch does not act).
- NL reach factor over the 1,000 draws, median (5-95%): ca 0.23 (0.11-0.39); cb 0.33 (0.20-0.48).
- Result: SERVICE's Shapley value, before -> after (paragraph "After phase 8b" in SUMMARY.md):
  - ratio: -0.513 -> -0.095 with full-priority reallocation; -0.30 -> -0.125 without;
  - installed-compute delay at 28 q: +26.7 -> +5.9 months with; +31.3 -> +9.8 without;
  - censoring: 9.2% -> 0% with; 30.6% -> 1.4% without.
  - The all-ours ratio median is at a mass point: 1.0 in 53.5% of draws.
- No model, params or config change.
