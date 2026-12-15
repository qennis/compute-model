# Campaign brief: West (power electronics, magnet stocks) (c14-westpower)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information of the current canonical run (p6-10a81535e424, hill-climb round 10).

### `west.hw.power_electronics.essential`
- current: 0.2 | 0.6 | 1 share
- grade none, method judgement; value of information 0.080 (measure: own); copula group -
- definition: Used only with model.west_hardware. Share of compute lost per unit of missing GaN power stages. Below 1, silicon parts substitute at lower density. No source.
- current derivation: Explicit judgement by the model sessions (see parameter_history.csv). No evidence row supports the values. The row calls itself a placeholder or an assumption.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `west.nd_magnet.stock_months`
- current: 1 | 2.5 | 12 months
- grade C, method bounding; value of information 0.058 (measure: own); copula group -
- definition: Phase 3, model.west_inputs p3. NdFeB magnets beyond the dysprosium grades (site input: fans, pumps, chillers). Not under a Chinese control today (the October 2025 extension is suspended); cut in the truce-collapse retaliation (TC, TCf and TC6 at retal.TC.depth, the retaliation of every headline pair) and in the R4 stress test, not in R2w. Row copied from west.dy_magnet.stock_months (placeholder). [Hill-climb NT, 2026-10-23 (D-HC-09): stale note corrected: it said cut only in R4; values unchanged.]
- current derivation: B10-033 puts NdFeB magnet stocks at 1|2.5|6 months (B2: US imports ran 1.2 months short in 2025). The range contains it, with the same central; its high, 12, is the dysprosium row's (B2-006), from which it was copied (phase-7 review, 2026-10-16).
- evidence rows now: B10-033;B2-006
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
