# LOG DUVi-R2
- Read brief, COMMON, prompt, report Appendices D and F; model outcome measures (phase2, bchina, china). Found the model normalised (conv.* = 1): throughput/yield inputs have no counterpart; absolute level only via conv.output_mh100e_q.
- Took R1's assumptions.csv (commit 6d3c7f6). Built cts_assumptions.yaml (build_cts_overlay.py), decomp.py (harness; batch vs per-draw check: difference 0 on four configurations), shapley.py.
- First run calibrated the starting output without the within-2027 growth (F_base 153 vs 93); corrected the unit (spread over the four quarters), reran everything. First-run numbers are not reported.
- Ran 256 configurations x 1,000 draws (4 workers, about 2.5 minutes), the residual probe (5 settings), Shapley (median, mean, per draw). Wrote measure_mapping.md and decomposition_note.md.
- Lead note on 7 further CTS-dependent parameters: none is set at theirs; flagged in measure_mapping.md.
- Verifier fixes: residual diagnosis rewritten, probe2 (their old rules) run and registered, PERF/NONFAB/independence/censoring text, seeds filled.
