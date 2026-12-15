# Campaign brief: process tools (etch, track) (c2-process)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information rebuilt under FIX-047 (commit 29cc7ea; canonical run p6-8b51de7f305a).

### `etch.A_ramp_q`
- current: 4 | 10 | 16 quarters
- grade C, method judgement; value of information 0.069 (measure: own); copula group -
- definition: [Overnight cycle 0: range was -|4|-; widened for the robustness phase.] [2026-10-11 research (domestic response): range was 2|4|12; two independent secondary sources: both projections reach their end level in 2028-2030]
- current derivation: Explicit judgement by the session that last changed it (2026-10-11 research (domestic response)). Informed by evidence rows Q7-C-084, Q7-C-082. Nearest evidence (phase-7 review, 2026-10-16): Q7-C-084 (Yole) and Q7-C-082 (Goldman) put the localisation forecasts' end level in 2028-2030; from the model's start that is 4 quarters to the start of 2028 and 16 to the end of 2030, the ends. The central, 10, is a judgement.
- evidence rows now: Q7-C-084;Q7-C-082
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `etch.headroom`
- current: 0.45 | 0.75 | 1.6 ratio
- grade C, method judgement; value of information 0.066 (measure: own); copula group -
- definition: Etch capacity over litho capacity at t=0. [Overnight cycle 0: range was 1|1.1|1.3; widened for the robustness phase.] [2026-10-14 phase 4 sourcing: range was 0.5|1.1|1.6; B14, grade C (widen only): AI-subfleet etch headroom 0.45/0.75/1.15 (SMIC advanced 0.40/0.65/1.10, CXMT 0.85/1.0/1.25); the direction (etch-family tools bind at SMIC's advanced lines, litho has 1.4-2x slack) is grade B (CSIS from industry sources). Under model.fleet_split this row is the AI subfleet's headroom. Low end lowered from 0.5; the central stays] [phase 8 question 7: range was 0.45|1.1|1.6; the central moved to B14's 0.75 (etch binds at SMIC's advanced lines)]
- current derivation: Explicit judgement by the session that last changed it (2026-10-14 phase 4 sourcing). Cited without a row-level link: B14, CSIS, SMIC. Kept by the Q3 handoff with this evidence (Q3-P10, research/Q3/model_handoff.md, section 2. Idle tools; Quinn's decision 10): Hua Hong Wuxi Fab 7's 3.9 dry-etch tools per scanner (Q3-I-001, Q3-I-003, A) is a mature donor shape and must not be used for SMIC; B14's 0.45 / 0.75 / 1.15 remains the best estimate for the AI subfleet (B14-024), and the handoff keeps the row as it stands. Informed by evidence rows B14-024, Q3-I-001, Q3-I-003. Phase 8 (Quinn's answer to question 7): the central moves to 0.75, B14's level (B14-024): the direction the B-graded sources give (CSIS, CTS) is that etch, not litho, binds at SMIC's advanced lines, i.e. a headroom below 1; the ends stay 0.45 and 1.6.
- evidence rows now: B14-024;Q3-I-001;Q3-I-003
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `etch.esc.delta_q`
- current: 4 | 8 | 16 quarters
- grade none, method judgement; value of information 0.029 (measure: given the factor of china_soften); copula group china_soften (down)
- definition: Response lag. [Overnight cycle 0: range was 2|6|12; widened for the robustness phase.] [2026-10-11 research (domestic response): range was 2|6|16; primary: three years after Oct 2022 domestic etch ESCs are at small volume (Kema) or in R&D (Zhenbao)]
- current derivation: Explicit judgement by the session that last changed it (2026-10-11 research (domestic response)). No evidence row supports the values.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `svc.etch.chamber.drift_q`
- current: 0 | 0.02 | 0.06 share per quarter
- grade D, method transformation; value of information 0.031 (measure: own); copula group -
- definition: Phase 4. model.service_fade subsystems (etch, chamber; acts on yield). B13b rows: chamber condition and chamber-to-chamber matching between we. All grade C (engineering reasoning; no measured drift rate exists). Share of this subsystem's contribution lost per quarter with no OEM service, at a multipatterning node, with the fab's own routine correction loops still running. Sums of the rows.
- current derivation: The values of sourcing row B13c-011 (B13b (C). Context: wet clean every 100s of RF hours, dry clean 20-30 min per 10 RF h (Plasma-Therm/Corial blog, opened, ), adopted as they stand. Census C.1 (phase 7): reads B13c-011-c1, which supersedes B13c-011 (grade C -> D); values unchanged. Census rule (phase 8, CONVENTIONS.md section 2): reads B13c-011-c1, which supersedes B13c-011 (CEN7: grade C -> D).
- evidence rows now: B13c-011-c1
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `etch.esc.mean_yr`
- current: 0.8333 | 1.5 | 2.7 years
- grade C, method bounding; value of information 0.034 (measure: own); copula group -
- definition: 12-24 months (C-grade, weak source). [Overnight cycle 0: range was 1|1.5|2; widened for the robustness phase.]
- current derivation: P1A-049: an ESC is typically replaced every 12-24 months (18 in a case study), a cycle of 1-2 years. The range covers it; the central, 1.5 years, is the 18-month case study, and the range was widened to 0.83-2.7 years for the robustness phase, as the row's note records (phase-7 review, 2026-10-16).
- evidence rows now: P1A-049
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `etch.esc.pi`
- current: 0.2 | 0.7 | 1 share
- grade none, method judgement; value of information 0.017 (measure: own); copula group -
- definition: [Overnight cycle 0: range was 0.4|0.7|1; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `etch.M0_rel`
- current: 0.3 | 1 | 2 ratio
- grade C, method judgement; value of information 0.019 (measure: own); copula group -
- definition: Baseline etch tool imports as a multiple of litho's import rate (litho.M0/litho.N_W0) x etch.N_W0. [Overnight cycle 0: range was 0.5|1|1.2; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). Informed by evidence rows B20-004. Nearest evidence (phase-7 review, 2026-10-16): B20-004 puts etch inflow relative to scanner inflow at 0.8|2|5, in the same units, on SMIC's advanced lines in 2023-25. That is SMIC's lines before the cut, not China's from 2027; the row keeps 0.3|1|2. Census C.1 (phase 7): reads B20-004-c1, which supersedes B20-004 (page_or_figure '' -> CTS pp); values unchanged. Census rule (phase 8, CONVENTIONS.md section 2): reads B20-004-c1, which supersedes B20-004 (CEN7: page_or_figure '' -> CTS pp).
- evidence rows now: B20-004-c1
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `track.A_rel_start`
- current: 0.03 | 0.09 | 0.2 x imports
- grade C, method judgement; value of information 0.016 (measure: own); copula group -
- definition: Phase 3, model.japan_items. Domestic track deliveries relative to imports at the start. B12, grade B: Kingsemi 7.9% of Chinese purchases in 2025 (7.6% in 2024, 10.4% in 2023), flat for three years.
- current derivation: Explicit judgement by Phase 3, model. Informed by evidence rows B12-041. Cited without a row-level link: B12. Nearest evidence (phase-7 review, 2026-10-16): B12-041 (grade B): Kingsemi has 7.9% of Chinese track purchases (7.6% in 2024, 10.4% in 2023); as deliveries relative to imports, s / (1 - s), that is 0.086, the central rounded. The ends are a judgement.
- evidence rows now: B12-041
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
