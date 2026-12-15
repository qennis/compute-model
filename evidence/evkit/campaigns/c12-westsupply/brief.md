# Campaign brief: West magnet and gallium supply (c12-westsupply)

Parameters chosen by `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` on the value of information of the current canonical run (p6-430f212b9155, hill-climb round 7).

### `west.nd_magnet.exposure`
- current: 0.05 | 0.41 | 0.95 share
- grade C, method judgement; value of information 0.132 (measure: own); copula group -
- definition: Hill-climb block MG (D219). model.nd_magnet_share split (default): the share of new US AI data-centre cooling capacity whose motors (fans, pumps, chiller compressors) use sintered NdFeB magnets without dysprosium; west.nd_magnet.china_share = this x west.nd_magnet.origin_share (the Chinese share of those magnets, measured on US Census imports). A judgement: the phase-3 product 0.05 | 0.35 | 0.8 divided by origin_share's central 0.85, ends rounded outward. EC fans with external rotors run on ferrite (P4A-052), permanent-magnet pumps and magnetic-bearing chillers on NdFeB (P4S-055); no record of the shares. Not read under nd_magnet_share joint (variant nd_magnet_joint).
- current derivation: Explicit judgement (hill-climb block MG, D219): the share of new US AI data-centre cooling capacity whose motors (fans, pumps, chiller compressors) use sintered NdFeB magnets, the unmeasured first factor of west.nd_magnet.china_share (= this row x west.nd_magnet.origin_share under model.nd_magnet_share split). The phase-3 judgement of the product, 0.05 | 0.35 | 0.8, divided by origin_share's central 0.85: 0.059 | 0.412 | 0.941, written 0.05 | 0.41 | 0.95 (each end rounded outward, so nothing narrows: the product's range under split, 0.6 x 0.05 = 0.03 to 0.95 x 0.95 = 0.90, contains the old 0.05-0.8; its central 0.41 x 0.85 = 0.349, the old 0.35). No evidence row measures it; the records that inform it point both ways: ebm-papst's external-rotor EC fans run on ferrite magnets (P4A-052, grade B; campaign c5-west's note on capture C-70e9d3f0f5af235f: CRAH and fan-wall fans of that design ar
- evidence rows now: P4A-052;P4S-055;B10-035;P4A-051
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `west.nd_magnet.supply_own`
- current: 0.62 | 1.5 | 4.2 ratio
- grade C, method judgement; value of information 0.050 (measure: own); copula group -
- definition: Hill-climb block SO (D224). model.nd_magnet_supply own (default; read under model.west_supply own_gate, own_net or own): the West's buyers' whole supply capacity of sintered NdFeB magnets (all origins, Chinese included, as every west.<j>.supply_own row) over their baseline demand at t=0, in place of west.supply_slack x west.nd_magnet.supply_ratio0. The non-Chinese part is not this row: it is west.nd_magnet.origin_share's complement (and west.spare_china_share for the spare). A judgement: the old belief re-expressed (D-HC-26 addendum, block FX3): the 1st, 50th and 99th percentiles of the old product west.supply_slack (1 | 1.5 | 2) x supply_ratio0 (0.6 | 1.2 | 1.8) on the canonical sampler, 0.73 | 1.7 | 3.3 (before: 0.6 | 1.8 | 3.6, the product's corners and centrals; no evidence moved); no record measures world sintered-NdFeB capacity (world demand about 250-270 kt a year, P4A-051; China about 94% of output, P4S-017). Under model.west_floor unsourced nd_magnet keeps the baseline's order as a floor (west.sites_p3.own_floor), so a value below 1 means no spare, never a slower baseline. Not read under nd_magnet_supply common (variant nd_magnet_supply_common).
- current derivation: Explicit judgement (hill-climb block SO, D224): the West's buyers' whole supply capacity of sintered NdFeB magnets (all origins, Chinese included) over their baseline demand at t=0, the quantity every west.<j>.supply_own row is (west.transformer.supply_own: supply over demand with imports; west.battery.supply_own: world cell capacity over demand, its Chinese spare in west.battery.spare_china). model.west._sites multiplies demand by this ratio for capacity and takes the Chinese part of normal supply from china_share (exposure x origin_share) and of the spare from west.spare_china_share, so a non-Chinese-only ratio would count China's supply as missing at baseline. The record does not bound the ratio: P4A-051 (grade C) puts world NdFeB demand at about 250-270 kt a year and P4S-017 (grade C) China at about 94% of world sintered output, but no evidence row measures world (or Chinese) sintere
- evidence rows now: P4A-051;P4S-017;MG1-001;MG1-002;MG1-003;MG1-004;P4A-023;P4A-061;P4S-016;B3_episodes-001.1
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `west.nd_magnet.supply_growth`
- current: 0.02 | 0.03 | 0.06 per quarter
- grade none, method judgement; value of information 0.040 (measure: own); copula group -
- definition: Phase 3, model.west_inputs p3. NdFeB magnets beyond the dysprosium grades (site input: fans, pumps, chillers). Not under a Chinese control today (the October 2025 extension is suspended); cut in the truce-collapse retaliation (TC, TCf and TC6 at retal.TC.depth, the retaliation of every headline pair) and in the R4 stress test, not in R2w. Row copied from west.dy_magnet.supply_growth (placeholder). [Hill-climb NT, 2026-10-23 (D-HC-09): stale note corrected: it said cut only in R4; values unchanged.]
- current derivation: Explicit judgement by Phase 3, model. No evidence row supports the values. The row calls itself a placeholder or an assumption. Hill-climb NT (2026-10-23, D-HC-09): stale note corrected (nd_magnet is cut in TC, TCf and TC6 as well as R4); values unchanged.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)

### `west.gallium.supply_growth`
- current: 0.02 | 0.03 | 0.06 per quarter
- grade none, method judgement; value of information 0.046 (measure: own); copula group -
- definition: Used only with model.west_hardware. Placeholder.
- current derivation: Explicit judgement by the model sessions (see parameter_history.csv). No evidence row supports the values. The row calls itself a placeholder or an assumption.
- evidence rows now: none
- definition card: none (write the definition from the parameter note and the model code; the verifier sees the card if one exists)
