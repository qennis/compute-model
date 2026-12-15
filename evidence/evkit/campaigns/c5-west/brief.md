# Campaign brief: West (c5-west)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information of the current canonical run (p6-6fa8548e7d22, hill-climb round 1).

### `west.nd_magnet.china_share`
- current: 0.05 | 0.35 | 0.8 share
- grade C, method judgement; value of information 0.045 (measure: own); copula group -
- definition: Phase 3, model.west_inputs p3. Share of sites whose cooling needs NdFeB magnets without dysprosium (EC fans, pump and chiller motors) x the Chinese share of those magnets. The second factor is west.nd_magnet.origin_share; the first is unsourced (B10: magnet mass per MW of cooling not found), so the product is a wide placeholder.
- current derivation: Explicit judgement by Phase 3, model. Informed by evidence rows B10-032. Cited without a row-level link: B10. The row calls itself a placeholder or an assumption. Nearest evidence (phase-7 review, 2026-10-16): B10-032 (grade A): China's share of US magnet supply, direct and embedded, is 0.67|0.85|0.95. That is only the second factor of this row; the share of sites whose cooling needs NdFeB magnets is unsourced.
- evidence rows now: B10-032
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `west.src_flex_lag_q`
- current: 2 | 6 | 16 quarters
- grade none, method judgement; value of information 0.038 (measure: own); copula group -
- definition: Used only with west_mode: sites. Quarters from an input shortfall in a source with inputs (solar_storage) to replacement power from the free sources (grid, gas) for the moved share west.src_flex of that step's unbuilt gate. The moved power is built at once when the lag ends, on top of the free sources' gate and with no input or capacity check (model/west.py and model/bwest.py _sites; their limits sit in the gate), so the lag is the whole delay to energise the replacement (diverting planned grid or gas power, or short-lead gas sets), not the time to build grid or gas capacity from scratch. If interconnection or turbine queues stop grid and gas from making up the shortfall at all, that is west.src_flex near 0, not a long lag: evidence on queues bears on the two rows together. No source; a judgement. [Hill-climb NT, 2026-10-23 (D-HC-09): the note's reasoning (turbine and interconnection queues argue for long) read the lag as time to build capacity, which the model leaves to the gate and to west.src_flex (the definition card of west.src_flex_lag_q); values unchanged.]
- current derivation: Explicit judgement by the model sessions (see parameter_history.csv). No evidence row supports the values. The row calls itself a placeholder or an assumption. Hill-climb NT (2026-10-23, D-HC-09): the note now defines the quantity (from its definition card); values unchanged.
- evidence rows now: none
- definition card: docs/evkit/cards/west.src_flex_lag_q.md

### `west.nd_magnet.soften_full_q`
- current: 16 | 28 | 60 quarters
- grade C, method judgement; value of information 0.028 (measure: own); copula group -
- definition: Phase 3, model.west_inputs p3. NdFeB magnets beyond the dysprosium grades (site input: fans, pumps, chillers). Not under a Chinese control today (the October 2025 extension is suspended); cut in the truce-collapse retaliation (TC, TCf and TC6 at retal.TC.depth, the retaliation of every headline pair) and in the R4 stress test, not in R2w. Row copied from west.dy_magnet.soften_full_q (placeholder). [Hill-climb NT, 2026-10-23 (D-HC-09): stale note corrected: it said cut only in R4; values unchanged.]
- current derivation: Explicit judgement by Phase 3, model. Informed by evidence rows B3-002, B3-001. The row calls itself a placeholder or an assumption. Nearest evidence (phase-7 review, 2026-10-16): B3-002 puts west.dy_magnet.soften_full_q at 16|28|60 quarters: the same values, for dysprosium magnets. NdFeB magnets beyond the Dy grades have no row of their own; the generic row, B3-001, has 4|20|60. Hill-climb NT (2026-10-23, D-HC-09): stale note corrected (nd_magnet is cut in TC, TCf and TC6 as well as R4); values unchanged.
- evidence rows now: B3-002;B3-001
- definition card: docs/evkit/cards/west.nd_magnet.soften_full_q.md

### `west.tungsten.alpha`
- current: 0 | 0.3 | 1 share
- grade none, method judgement; value of information 0.026 (measure: given the factor of west_adjust); copula group west_adjust (up)
- definition: Used only with model.west_hardware. Share of the lost Chinese supply replaced after resp_lag_q.
- current derivation: Explicit judgement by the model sessions (see parameter_history.csv). No evidence row supports the values.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `west.gallium.supply_ratio0`
- current: 0.6 | 1.2 | 1.8 ratio
- grade none, method judgement; value of information 0.023 (measure: own); copula group -
- definition: Used only with model.west_hardware. Placeholder. [2026-10-10: range was 0.5-1.5; now a multiplier on west.supply_slack under west_mode: sites (segments reads it alone).]
- current derivation: Explicit judgement by the session that last changed it (2026-10-10). No evidence row supports the values. The row calls itself a placeholder or an assumption.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `west.tungsten.sub_cover`
- current: 0 | 0.5 | 1 share of China share
- grade none, method judgement; value of information 0.021 (measure: given the factor of west_adjust); copula group west_adjust (up)
- definition: Used only with model.west_hardware. Placeholder.
- current derivation: Explicit judgement by the model sessions (see parameter_history.csv). No evidence row supports the values. The row calls itself a placeholder or an assumption.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `west.dy_magnet.design_out`
- current: 0 | 0.7 | 0.95 share
- grade C, method transformation; value of information 0.020 (measure: given the factor of west_adjust); copula group west_adjust (up)
- definition: Share of the Dy-grade magnet need a cut leaves unmet (after rerouting and the supply response, and of the allied-node loss through node JP) that redesign removes once design_lag_q has passed (induction motors, drives without heavy rare earths; model/west.py and model/bwest.py _sites: applied to the loss, not to all use). Motors that are already ferrite or Dy-free are outside the exposed share west.dy_magnet.china_share ('0 means Dy-free or ferrite motors suffice'), so the ferrite-fan record below bears on that row, not on this one; the induction-chiller and drive records bear on this one. Added 2026-10-12 (magnet research): facility fans are already ferrite (ebm-papst documentation), induction chillers cost about 2% more motor energy (DOE), drive magnets need very little dysprosium (DOE). No measurement of the share: wide, central is judgement. [Hill-climb NT, 2026-10-23 (D-HC-09): definition corrected from a share of all magnet need to a share of the unmet need, and the ferrite-fan record placed with the exposure row (the definition card of west.dy_magnet.design_out); values unchanged.]
- current derivation: The values of sourcing row B2-007 (Arnold 2015 (opened); TDK (snippet); Adams Magnetic and ebm-papst (opened in earlier memo); DOE 2022), adopted as they stand. Hill-climb NT (2026-10-23, D-HC-09): the note's definition corrected to the share of the unmet need the code applies it to; values unchanged.
- evidence rows now: B2-007
- definition card: docs/evkit/cards/west.dy_magnet.design_out.md

### `west.battery.stock_months`
- current: 1 | 2 | 12 months
- grade C, method bounding; value of information 0.019 (measure: own); copula group -
- definition: No aggregate inventory exists. Ledger proxies (P3S-065, C-grade, derived): 3-12 months of national installs; one developer's safe-harbored stock alone is ~2 months (P3S-063, B). Central 6 is the middle of that range, revised 2026-10-09 from the prompt's 2. Safe harbor is a tax status, not a warehouse count. [Overnight cycle 0: range was 2|6|12; widened for the robustness phase; central reverted.]
- current derivation: P3S-063: one developer's safe-harboured battery stock is about 2 months of US installs; P3S-065 puts the stock at roughly 3-12 months (an inference). The range, 1-12, covers both; the central is the one-developer figure (phase-7 review, 2026-10-16).
- evidence rows now: P3S-063;P3S-065
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
