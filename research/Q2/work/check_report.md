# Independent check report (Q2)

## Verified OK
- Code: CTS hand check S=3.0, O=3.25, kappa=4.6, A=500, L=38 gives 0.8854. Both validate_cts.py and yield_model (window_W, P_overlay_ref, m_exponent) give the same value. Re-running validate_cts.py in scratch reproduces validation_cts.csv.
- Rayleigh tail, Gauss-Hermite over CD (GH 0.0981 vs Monte Carlo 0.0977), crossing() interpolation, Weibull beta formula, node-factor formula (and the handoff D_AI/D_rest identity), sample() P10/P50/P90 for pos/frac/pwl, and calibrate_focus all check out.
- About 150 numbers were compared: SUMMARY table (36 cells), handoff Δ50/β table (48), node-factor table (18), quarters table (12), operating-point sweep and cliff.csv values. All match to rounding, except the items below.
- claims.csv: 136 rows, 8 rejected, grades 46A/7B/67C/8D (128 accepted). Every non-W claim_id in node_parameters.csv exists. No parameter cites a rejected claim.

## Discrepancies, by severity

1. **Litho-limited OPO range is wrong** (operating_point.md l.46-47 and the SUMMARY "SMIC's operating point" table). The text says 3.75-4.25 nm at the central window, W/O 0.75-0.85, and 3.25-3.5 nm at the low-end window.
   - The sweep shows Ydie P50 = 0.47 at 3.75 and 0.36 at 4.25. The target of 0.30-0.40 is reached at OPO ≈ 4.1-4.5 nm (0.419 at 4.0, 0.359 at 4.25, 0.299 at 4.5, from my re-run).
   - Correct values: central window needs about 4.1-4.5 nm, W/O ≈ 0.70-0.77. Linear ΔOV50 ≈ 0.8-0.9 nm (0.91 at 4.0) and RSS ≈ 2.8 nm.
   - At the low-end window (S=2.6) the need is about 3.4-3.75 nm.
   - The sweep stops at 4.0, so the 4.25 upper bound has no support in the outputs.
2. **Defect-limited row** (operating_point.md l.7 and l.44; SUMMARY table). It says linear ΔOV50 2.0-2.5 and RSS 3.7-4.0 for OPO 2.0-2.75. The sweep P50 gives linear 2.46 → 1.73 and RSS 3.98 → 3.53. It should read 1.7-2.5 and 3.5-4.0. The "factor ~2.5 between readings" shifts to about 2-3.
3. **interview_questions.md Q5.** It asks whether 3 → 4 nm OPO costs "about 5-10% of yield, or more". The model gives about 0.96 → 0.68 (650 mm²) and about 0.94 → 0.62 (500 mm², S=3), a loss of roughly 30 points. The question should state the model prediction.
4. **SUMMARY, "Shape" bullet.** "First 10% lost at about half the Δ50": RSS is 0.56 (2.06/3.67), but linear for N+2 is 0.38 (0.70/1.85), and for 7nm 0.25. The text should say so.
5. **SUMMARY, "Answer".** "Roughly an order of magnitude in tolerable error" is overstated for the default RSS case: 28nm/N+2 = 3.7×, 28nm/N+3 = 5.5×. Only the linear case reaches 6-12×.
6. **"Loss at zero added error is 0-2%"** (model/README.md; yield_model.py docstring; Q2-D-009 "0-2% at all nodes"). This holds only at P50. cliff.csv Y_window_today_P10 is 0.696 for N+3 and 0.963/0.964 for N+2 and 7nm generic. LOG flags only N+3. The text should say "P50".
7. **kappa range inconsistent across files.**
   - yield_model.py l.55 says 0.5-1% gives "kappa up to ~5.5". README and LOG say 0.5% gives 6.9 (the code gives 6.85; 5.5 is the 0.75% case).
   - validate_cts.py's comment says "m fixed = 1", but the code solves m (0.93 / 1.84 / 4.74). The slide's geometry (100 mm², 14 passes) fixes m = 1.
   - With m = 1, 0.5% at 5 nm gives kappa ≈ 5.3 and only 2.5% loss at 6 nm, so kappa 6.9 contradicts the slide's ~4%.
   - At 1% the free-m kappa is 4.53, below 4.6. "Least steep" holds only for m = 1.
8. **SUMMARY, "Nine low-weight claims could not be re-opened".** claims.csv has 13 accepted/corrected claims whose notes say "not re-verified/re-opened": 1-015, 2-009, 2-014, 2-018, 2-019, 2-021, 2-022, 2-039, 2-042, 3-016, 3-025, 3-026, 3-027. Q2-2-042 feeds M_bu in node_parameters.csv (bottom-up check, not the curves), so "no curve depends on them" holds only for the curves.
9. **Grades in node_parameters.csv.**
   - CXMT G4 `L` is graded C but cites Q2-D-006, which is D.
   - `E_half` is graded C but cites D-008, which is D.
   - 7nm/N+2 `DOF` is graded A, but Q2-3-006 is a 10nm-node LELELE M1 value (70-86 nm), and the P10 of 65 nm is below it.
   - SUMMARY's D list omits Q2-3-011, Q2-3-013 and Q2-D-012, all grade D.
10. **operating_point.md l.39.** "CTS uses [30,40,50]" for SMIC is the NXT:2100i case in Q2-C-010. The 1980i case is [18,32,45], which is closer to SMIC's mostly-1980i fleet.
11. **SUMMARY, "Overlay dominates".** "Usable DOF ≈ 2-3× today's focus budget" is really DOF/29 nm = 2.1 (N+3) to 4.8 (28nm). The comparison of overlay against focus Δ50 in different units is only meaningful under the grade-D placeholder rates. The handoff's "quarters to half = Δ50 ÷ rate" is also not exact for combined channels (N+2: 3.67/0.33 = 11 vs 9.5).
12. **Minor code and doc items.**
    - P_window_ref GH has a kink at |d|=E. Test case P=0.0425 (GH) vs 0.0439 (Monte Carlo), about 1% in yield. Negligible.
    - validate_cts.py l.48 comment and l.3 docstring promise a "this model's window term" comparison that is not implemented.
    - run_curves.py docstring says "about a minute"; README says about 5 minutes.
    - SUMMARY "β ≈ 2-3.5" omits the linear-overlay β of 1.3-1.9 and the CXMT focus β of 1.7.
    - Q2-D-004 derives N+3 S = 2.0/2.4/2.9; the parameters use 2.0/2.5/3.0.
