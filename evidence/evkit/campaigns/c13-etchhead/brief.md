# Campaign brief: process tools (etch) (c13-etchhead)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information of the current canonical run (p6-10a81535e424, hill-climb round 10).

### `etch.headroom`
- current: 0.45 | 0.75 | 1.6 ratio
- grade C, method judgement; value of information 0.120 (measure: own); copula group -
- definition: Etch capacity over litho capacity at t=0. [Overnight cycle 0: range was 1|1.1|1.3; widened for the robustness phase.] [2026-10-14 phase 4 sourcing: range was 0.5|1.1|1.6; B14, grade C (widen only): AI-subfleet etch headroom 0.45/0.75/1.15 (SMIC advanced 0.40/0.65/1.10, CXMT 0.85/1.0/1.25); the direction (etch-family tools bind at SMIC's advanced lines, litho has 1.4-2x slack) is grade B (CSIS from industry sources). Under model.fleet_split this row is the AI subfleet's headroom. Low end lowered from 0.5; the central stays] [phase 8 question 7: range was 0.45|1.1|1.6; the central moved to B14's 0.75 (etch binds at SMIC's advanced lines)]
- current derivation: Explicit judgement by the session that last changed it (2026-10-14 phase 4 sourcing). Cited without a row-level link: B14, CSIS, SMIC. Kept by the Q3 handoff with this evidence (Q3-P10, research/Q3/model_handoff.md, section 2. Idle tools; Quinn's decision 10): Hua Hong Wuxi Fab 7's 3.9 dry-etch tools per scanner (Q3-I-001, Q3-I-003, A) is a mature donor shape and must not be used for SMIC; B14's 0.45 / 0.75 / 1.15 remains the best estimate for the AI subfleet (B14-024), and the handoff keeps the row as it stands. Informed by evidence rows B14-024, Q3-I-001, Q3-I-003. Phase 8 (Quinn's answer to question 7): the central moves to 0.75, B14's level (B14-024): the direction the B-graded sources give (CSIS, CTS) is that etch, not litho, binds at SMIC's advanced lines, i.e. a headroom below 1; the ends stay 0.45 and 1.6.
- evidence rows now: B14-024;Q3-I-001;Q3-I-003
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `etch.us_vendor_share`
- current: 0.5 | 0.62 | 0.8 share of fleet
- grade B, method bounding; value of information 0.054 (measure: own); copula group -
- definition: Used only with model.service_vendors: share. Share of Western etch and deposition tools from US vendors (Lam, AMAT), whose service stops with the US lever; the rest (TEL, Hitachi, Kokusai) stops with the JP lever. Same range as ymtc.us_share. World etch sales 2009: Lam 41%, AMAT 17%, TEL 28%, Hitachi 8% (Gartner via EE Times, secondary, old), so 0.62 of the US and Japanese total; no split of China's installed base found. [2026-10-13 phase 3 sourcing: range was 0.4|0.6|0.8; B12, grade B: customs origin of China's dry-etch tool imports gives a US-vendor share of 0.56-0.76 (Japan 24-42% of the dry-etch line, Malaysia and Singapore being Lam and Applied Materials). Low end raised from 0.4, central from 0.6]
- current derivation: B12-028 puts the US-brand share of China's etch and deposition imports at 0.56|0.66|0.76 (2025 customs origin: USA, Singapore and Malaysia 56.5%, Japan 23.4%). The range, 0.5-0.8, covers it; the central, 0.62, comes from Gartner's 2009 world etch shares, a little below the row's 0.66 (phase-7 review, 2026-10-16).
- evidence rows now: B12-028
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `etch.esc.dom_end_yr`
- current: 2029 | 2031 | 2036 year
- grade none, method judgement; value of information 0.049 (measure: own); copula group -
- definition: [Overnight cycle 0: range was -|2031|-; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
