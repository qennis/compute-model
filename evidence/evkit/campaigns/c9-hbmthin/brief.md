# Campaign brief: HBM back end (c9-hbmthin)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information of the current canonical run (p6-02e25a9d3a50, hill-climb round 3).

### `hbm_thin.wheel_blade.cover_scale`
- current: 0.1 | 1 | 3 multiplier
- grade C, method judgement; value of information 0.071 (measure: own); copula group -
- definition: Stockholding of wheels and blades is unsourced (the SMIC >12 months figure, P1A-018, is for fab parts, not packaging consumables). They are storable, so the range is wide: 1.2 to 36 months at central stock.cover_months. Web search 2026-10-09 (secondary, unverified): DISCO lead times reported at 12-18 months, which would encourage stocking.
- current derivation: Explicit judgement by the model sessions (see parameter_history.csv). Informed by evidence rows P1A-018. Cited without a row-level link: SMIC. The row calls itself a placeholder or an assumption. Nearest evidence (phase-7 review, 2026-10-16): B12-076 puts stocks of blades and wheels at 3|12|24 months (own reasoning, no data); at the common cover's central of 12 months its 12 months give the central, 1. The ends, 1.2 and 36 months at that cover (the row's note), are wider than the row's 3 and 24 and unsourced. Census C.1 (phase 7): reads B12-076-c1, which supersedes B12-076 (grade C -> D); values unchanged. Census rule (phase 8, CONVENTIONS.md section 2): reads B12-076-c1, which supersedes B12-076 (CEN7: grade C -> D).
- evidence rows now: B12-076-c1;P1A-018
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `hbm_thin.wheel_blade.delta_q`
- current: 2 | 6 | 16 quarters
- grade none, method judgement; value of information 0.043 (measure: given the factor of china_soften); copula group china_soften (down)
- definition: Response lag. [Overnight cycle 0: range was 2|6|12; widened for the robustness phase.]
- current derivation: Explicit judgement by the session that last changed it (Overnight cycle 0). No evidence row supports the values.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `hbm_thin.wheel_blade.alpha`
- current: 0 | 0.3 | 1.0 share
- grade none, method judgement; value of information 0.042 (measure: given the factor of china_soften); copula group china_soften (up)
- definition: Response rate: share of import shortfall replaced by extra domestic supply.
- current derivation: Explicit judgement by the model sessions (see parameter_history.csv). No evidence row supports the values.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `hbm.headroom`
- current: 0.15 | 0.6 | 1.6 ratio
- grade C, method judgement; value of information 0.051 (measure: own); copula group -
- definition: Capacity of the HBM chain over logic output at t=0, common to all HBM steps (each step multiplies it by its own headroom). Spans both regimes: below 1 HBM binds at baseline, above 1 litho or etch does. Secondary analyst summaries say HBM is the bottleneck (see docs/history/SOURCING_LEADS.md); not applied to the central. [Overnight cycle 3: range was 0.5|1.1|1.6; lower end lowered: CXMT's HBM push may be overstated (no HBM project in its prospectus; Tom's Hardware, TechNews).] [2026-10-11 research: range was 0.25|1.1|1.6; central moved below 1 on two independent secondary sources for the direction (SemiAnalysis; Reuters Sep 2026 on Ascend prices up 20-50% from HBM shortage); the level is SemiAnalysis-derived only (0.16 in 2026, 0.24-0.8 at 2027Q1) and soft. Low end widened only]
- current derivation: Explicit judgement by the session that last changed it (2026-10-11 research). Cited without a row-level link: SemiAnalysis. The Q7 handoff keeps it (Q7-P26, research/Q7/model_handoff.md, section 4 (hbm.headroom, step multipliers, growth); Quinn's decision 10) with this evidence, none of which measures headroom: the HBM share of CXMT's DRAM wafers by story, 1.9% (end-2025), 8.6% (end-2026) and 13.1% (end-2027) on the SemiAnalysis path, 14% (TechNews 50k/350k), 20% (MK 60k/300k, D) (Q7-A-055); yields of 21-25% (Q7-A-092/095); Tongfu's ~3k wafers-a-month line (Q7-A-001); two unlinked Shanghai items (Q7-A-100, Q7-A-098); HBM scarcity in Chinese AI-chip prices, not attributed to front or back end and not used (Q7-A-081); and, from section 0.3, what looks binding (DRAM-wafer allocation, Q7-A-094, and front-end yield; stacking capacity poorly documented, Q7-A-054, D) is not one of the five back
- evidence rows now: Q7-A-055;Q7-A-092;Q7-A-095;Q7-A-001;Q7-A-100-c1;Q7-A-098;EVK32-Q7-A-081;Q7-A-094;Q7-A-054
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
