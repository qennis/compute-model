# Campaign brief: China domestic consumables (HBM thinning, etch) (c11-domcons)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information of the current canonical run (p6-430f212b9155, hill-climb round 7).

### `hbm_thin.wheel_blade.dom_share_end`
- current: 0 | 0 | 1 share
- grade none, method judgement; value of information 0.070 (measure: own); copula group -
- definition: Web search 2026-10-09 (secondary, unverified): Guangli (光力科技) says domestic soft dicing blades are in small-volume sales and hard blades in customer validation (Aug 2026, via 10jqka); no domestic share figure and nothing on thinning wheels. Central 0.25 is a judgement, not a sourced value. [Overnight cycle 0: range was 0|0.25|0.8; widened for the robustness phase; central reverted.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `etch.sic_ring.dom_share_end`
- current: 0 | 0.5 | 1 share
- grade none, method judgement; value of information 0.064 (measure: own); copula group -
- definition: Placeholder ramp target.
- current derivation: Explicit judgement by the model sessions (see parameter_history.csv). No evidence row supports the values. The row calls itself a placeholder or an assumption.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `hbm_thin.tau_D_rel`
- current: 0.2 | 0.5 | 1 ratio
- grade none, method judgement; value of information 0.051 (measure: own); copula group -
- definition: Placeholder; own row so Morris reports it separately.  [Overnight cycle 0: range was 0.3|0.5|0.8; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values. The row calls itself a placeholder or an assumption.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
