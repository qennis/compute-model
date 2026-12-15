# Campaign brief: scanner service (c3-scanner)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information rebuilt under FIX-047 (commit 29cc7ea; canonical run p6-8b51de7f305a).

### `litho.light_src.delta_q`
- current: 2 | 6 | 16 quarters
- grade none, method judgement; value of information 0.055 (measure: given the factor of china_soften); copula group china_soften (down)
- definition: Response lag. [Overnight cycle 0: range was 2|6|12; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values.
- evidence rows now: none
- definition card: docs/evkit/cards/litho.light_src.delta_q.md

### `svc.scanner.handling.recal`
- current: 0.1 | 0.9 | 1 share
- grade D, method bounding; value of information 0.047 (measure: given the factor of china_soften); copula group china_soften (up)
- definition: Phase 4. model.service_fade subsystems (scanner, handling; acts on uptime). B13b rows: wafer handling (robots, pre-aligner, load ports). All grade C (engineering reasoning; no measured drift rate exists). Share of that drift Chinese servicers can correct on the tools they cover. [2026-10-14 phase 5 A2 range rule: range was 0.7|0.9|1.0; width rule for grade-C/unsourced ranges (high/low >= 3 or width >= central), flagged by the phase-4 audit; widened, central kept]
- current derivation: Evidence row B13b_subsystems-013.2 (0.7|0.9|1.0) widened to the project's width rule or on a second source, central kept (reviewed link, 2026-10-16; the row's note records the change). Census C.1 (phase 7): reads B13b_subsystems-013.2-c1, which supersedes B13b_subsystems-013.2 (grade C -> D); values unchanged. Census rule (phase 8, CONVENTIONS.md section 2): reads B13b_subsystems-013.2-c1, which supersedes B13b_subsystems-013.2 (CEN7: grade C -> D).
- evidence rows now: B13b_subsystems-013.2-c1
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `svc.scanner_q1.dose.drift_q`
- current: 0 | 0.005 | 0.02 share per quarter
- grade D, method transformation; value of information 0.037 (measure: own); copula group -
- definition: Phase 6 (R2). Q1 scanner table (research/Q1/drift_estimates.csv, row 'illumination and dose (incl. energy monitor)', yield columns; gross, before Chinese correction), AI subfleet at multipatterning nodes. Channel: cd. Drawn on its own, triangular with the mode at Q1's central (stochastic.triangular), no common factor (model.drift_draws independent). Q1 grade D (physical high C): no measured unserviced drift rate exists for any scanner.
- current derivation: Q1's yield drift for 'illumination and dose (incl. energy monitor)' (research/Q1/drift_estimates.csv), gross, as mk6.py read it (phase 6, R2).
- evidence rows now: Q1-DRIFT-003
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `svc.scanner_q1.handling.drift_q`
- current: 0 | 0.003 | 0.015 share per quarter
- grade D, method transformation; value of information 0.027 (measure: own); copula group -
- definition: Phase 6 (R2). Q1 scanner table (research/Q1/drift_estimates.csv, row 'wafer and reticle handling', uptime columns; gross, before Chinese correction), AI subfleet at multipatterning nodes. Channel: uptime. Drawn on its own, triangular with the mode at Q1's central (stochastic.triangular), no common factor (model.drift_draws independent). Q1 grade D: no measured unserviced drift rate exists for any scanner.
- current derivation: Q1's uptime drift for 'wafer and reticle handling' (research/Q1/drift_estimates.csv), gross, as mk6.py read it (phase 6, R2).
- evidence rows now: Q1-DRIFT-014
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `svc.scanner_q1.welle.drift_q`
- current: 0 | 0.0025 | 0.01 share per quarter
- grade D, method transformation; value of information 0.021 (measure: own); copula group -
- definition: Phase 6 (R2). Q1 scanner table (research/Q1/drift_estimates.csv, row 'projection lens: contamination (WELLE)', yield columns; gross, before Chinese correction), AI subfleet at multipatterning nodes. Channel: cd (transmission, through dose). Drawn on its own, triangular with the mode at Q1's central (stochastic.triangular), no common factor (model.drift_draws independent). Q1 grade D: no measured unserviced drift rate exists for any scanner.
- current derivation: Q1's yield drift for 'projection lens: contamination (WELLE)' (research/Q1/drift_estimates.csv), gross, as mk6.py read it (phase 6, R2).
- evidence rows now: Q1-DRIFT-006
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `svc.scanner_q1.setup.yield_loss`
- current: 0 | 0.2 | 0.33 share per event
- grade D, method transformation; value of information 0.021 (measure: own); copula group -
- definition: Phase 6 (R3). model.setup_mode event: v, the share of a tool's yield-value lost when critical-layer qualification is not restored after an event. Q1 drift_estimates.csv, set-up row: assumption, grade D.
- current derivation: Q1's drift table, set-up row (Q1-DRIFT-015): v, the share of a tool's yield-value lost when qualification is not restored after an event, 0|0.2|0.33, an assumption the row grades D (phase-7 review, 2026-10-16).
- evidence rows now: Q1-DRIFT-015
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `curve.n2.focus.d50`
- current: 51.469 | 65.072 | 78.926 nm
- grade C, method transformation; value of information 0.024 (measure: own); copula group -
- definition: Phase 6 (R1). Added error that halves yield (3-sigma-equivalent nm) for SMIC N+2, focus (research/Q2/curves/cliff.csv, P10/P50/P90). Drawn triangular on P10-P90 as Quinn specified (phase 6 R1). Q2 model, grade C for the window.
- current derivation: Q2's d50 for SMIC N+2, focus: P10/P50/P90 of research/Q2/curves/cliff.csv as low/central/high, rounded to 3 places (phase 6, R1; Quinn: P10-P90).
- evidence rows now: Q2-CLIFF-004
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `litho.light_src.k`
- current: 1 | 3 | 4 -
- grade none, method judgement; value of information 0.014 (measure: own); copula group -
- definition: Weibull shape. [Overnight cycle 0: range was 2|3|4; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
