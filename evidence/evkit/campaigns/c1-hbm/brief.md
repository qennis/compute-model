# Campaign brief: HBM back end (c1-hbm)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information rebuilt under FIX-047 (commit 29cc7ea; canonical run p6-8b51de7f305a).

### `hbm.bond.share_us`
- current: 0 | 0.1 | 0.3 share of group
- grade D, method transformation; value of information 0.045 (measure: own); copula group -
- definition: Phase 6 (Quinn's decision 7: re-centre on B21, grade C). model.hbm_vendors b21: share of the die bonding group's installed tools (domestic and other vendors included) cut with the US lever; tools from vendors on no lever (domestic, Korean, Israeli, Singaporean, European) are never cut. B21 (sourcing/B21.csv, K&S (US-listed, APAMA TCB, Singapore-made); customs 84864029 USA 5-8%), grade C. Small. A US-only cut barely reaches this group. [phase 7, Q7 Q7-P12: range was 0|0.03|0.1]
- current derivation: Adopted from the Q7 handoff (Q7-P12, research/Q7/model_handoff.md, section 2 (vendor / lever shares); Quinn's decision 10): K&S, with no China HBM-line observation: K&S is among Tongfu's bonder examples (Q7-A-088), with ASM and Shinkawa; if Chinese lines use flux/reflow or TC-CUF (Tongfu, Q7-A-104) the generic flip-chip vendors gain share; grade D. Values in the phase-6 canonical run: 0|0.03|0.1. Census rule (phase 8, CONVENTIONS.md section 2): reads B21-019-c1, which supersedes B21-019 (CEN7: source title corrected). Range rule (phase 8, question 1, CONVENTIONS.md section 2): unchanged: the handoff's range already holds the prior range at the ends that take the union; values 0 | 0.1 | 0.3. Census rule (phase 8, CONVENTIONS.md section 2): reads EVK32-Q7-A-032, which supersedes Q7-A-032 (EVK32: declares the derivation of low = 2 (the coding of '복수', multiple, as at least 2); quote, value 
- evidence rows now: Q7-P12
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `hbm_tsv.M0_rel`
- current: 0.3 | 1 | 2 ratio
- grade none, method judgement; value of information 0.033 (measure: own); copula group -
- definition: Baseline tool imports as a multiple of litho's import rate. High end widened to 2 on 2026-10-09: Epoch AI expects China's usable-HBM gap to narrow as domestic HBM ramps, i.e. HBM capacity growing faster than logic (secondary, unverified). Central not sourced. [Overnight cycle 0: range was 0.5|1|2; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values. Cited without a row-level link: Epoch.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `hbm_bond.tau_D_rel`
- current: 0.2 | 0.5 | 1 ratio
- grade none, method judgement; value of information 0.031 (measure: own); copula group -
- definition: Placeholder; own row so Morris reports it separately.  [Overnight cycle 0: range was 0.3|0.5|0.8; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values. The row calls itself a placeholder or an assumption.
- evidence rows now: none
- definition card: docs/evkit/cards/hbm_bond.tau_D_rel.md

### `hbm_bond.bond_head.dom_start_yr`
- current: 2027 | 2028 | 2032 year
- grade none, method judgement; value of information 0.030 (measure: own); copula group -
- definition: Own row (was a shared default). [Overnight cycle 0: range was -|2028|-; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values.
- evidence rows now: none
- definition card: docs/evkit/cards/hbm_bond.bond_head.dom_start_yr.md

### `hbm_metro.sensor_module.omega_q`
- current: 1 | 2 | 6 quarters
- grade none, method judgement; value of information 0.030 (measure: own); copula group -
- definition: Own row (was a shared default). [Overnight cycle 0: range was -|2|-; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values.
- evidence rows now: none
- definition card: docs/evkit/cards/hbm_metro.sensor_module.omega_q.md

### `hbm_depo.depo_kit.k`
- current: 1 | 2 | 4 -
- grade none, method judgement; value of information 0.030 (measure: own); copula group -
- definition: Placeholder; own row so Morris reports it separately. No ledger or search value. [Overnight cycle 0: range was 1.5|2|3; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values. The row calls itself a placeholder or an assumption.
- evidence rows now: none
- definition card: docs/evkit/cards/hbm_depo.depo_kit.k.md

### `hbm_tsv.alpha_tool`
- current: 0 | 0.9 | 1 share
- grade C, method transformation; value of information 0.049 (measure: given the factor of china_soften); copula group china_soften (up)
- definition: Response rate: share of lost tool imports replaced by extra domestic tools. [phase 7, Q7 Q7-P40: range was 0|0.3|1.0] [phase 8 range rule (question 1): range was 0.6|0.9|1; widen-only union with the phase-6 range 0|0.3|1.0]
- current derivation: Adopted from the Q7 handoff (Q7-P40, research/Q7/model_handoff.md, section 5 (domestic substitution); Quinn's decision 10): the verifier's +4-year band for TSV etch: tools in production elsewhere (Q7-C-033, Q7-C-011), a national etch share of 31% (Q7-C-082, C), no HBM or CXMT qualification, AMEC's stock of overseas parts (Q7-C-119); grade C. Values in the phase-6 canonical run: 0|0.3|1.0. Range rule (phase 8, question 1, CONVENTIONS.md section 2): the handoff's values (0.6 | 0.9 | 1) narrow the parameter or move its central on grade C/D evidence or judgement (handoff grade C), so the parameter takes the widen-only union with its phase-6 range (0 | 0.3 | 1.0) at the low and high ends, with the handoff's central as the PERT mode: 0 | 0.9 | 1. Census rule (phase 8, CONVENTIONS.md section 2): reads EVK32-Q7-C-119, which supersedes Q7-C-119 (EVK32: quote now includes the Q3 answer stating abo
- evidence rows now: Q7-P40
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `hbm_thin.A_ramp_q`
- current: 2 | 4 | 12 quarters
- grade none, method judgement; value of information 0.028 (measure: own); copula group -
- definition: Own row (was a shared default). [Overnight cycle 0: range was -|4|-; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values.
- evidence rows now: none
- definition card: docs/evkit/cards/hbm_thin.A_ramp_q.md
