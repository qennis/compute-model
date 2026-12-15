# EVKIT 4: definition cards (evkit prompt section 4), 2026-10-22

Docs only: no parameter, derivation or evidence row was changed, and no campaign was started.

## What was done
- **Targets.** The value-of-information ranking of phase 8b's canonical run `p6-8b51de7f305a` (`docs/gap_list.csv`, 255 parameters
  above noise, the same `voi_score` as `validation/results/worth_learning.csv` for every row). The top 60 learnable targets were
  taken as `evkit targets` ranks them before the card penalty (`voi x gapness`, learnable methods only, no `scenario.*` rows).
- **Preflight.** `evkit preflight` on those 60 (definitions from the gap list, no keywords): **27 of 60 need a definition card**,
  41.3% of the 60's value of information (0.876 of 2.120). All 27 are flagged as placeholders (their notes say "placeholder",
  "no source" or "own row (was a shared default)"). 6 are also counterfactual or model-internal by name (`design_out`,
  `sub_end_yr`, `dom_start_yr`, `tau_`), and 3 have definitions under 60 characters. The kit found 23 of 60 on the older model.
  The other 33 came out "discovery-only" only because no keywords were given; that verdict means nothing here.
- **Cards.** 37 cards in `docs/evkit/cards/`: one for each of the 27, and 10 more for kit drafts whose parameters are in the gap
  list (9 flagged, ranks 93-220, and `litho.light_src.delta_q`, rank 5, which is not flagged now). Every card was checked against the
  current `model/*.py` (with the batch twins `bchina.py` and `bwest.py`), `configs/toy.yaml` and `params/*.csv`.
  - 15 cards adopt a kit draft, corrected: `west.optics_module.sub_end_yr`, `.design_lag_q`, `.design_out`,
    `west.germanium.design_out`, `west.yttrium.design_lag_q`, `west.nd_magnet.design_lag_q`, `.design_out`,
    `west.dy_magnet.design_out`, `west.tungsten.design_out`, `.sub_end_yr`, `hbm_bond.bond_head.dom_start_yr`, `hbm_thin.A_ramp_q`,
    `litho.light_src.dom_end_yr`, `.delta_q`, `node.KR.battery.share`.
  - 22 are new.
  - 9 drafts were not adopted, because their parameters are below the noise floor and not targets: `etch.esc.r_keep`,
    `fleet.logic.ai_use_growth_q`, `hbm_depo.depo_kit.dom_share_end`, `hbm_depo.depo_kit.r_keep`, `hbm_depo.tau_D_rel`,
    `west.goes.dc_share`, `west.goes.reroute`, `west.inp.design_out`, `west.nd_magnet.china_share`.
- **Corrections to the drafts** (substance; line references were corrected throughout):
  - The nd_magnet rows were said to be cut "only in R4". TC and TCf, the headline retaliation, have cut nd_magnet since phase 4.
  - The cut date was given as "2027Q1"; it is `scenario.cut_start_q`, central 2027Q3.
  - `west.dy_magnet.design_out` is a transformation of B2-007, not a judgement.
  - `west.nd_magnet.design_out` is grade C, bounding.
  - `west.optics_module.sub_end_yr` was said to be unknown as to whether optics_module is in `soften_delayed`; it is not.
  - `west.tungsten.sub_end_yr` hedged on whether tungsten is in `soften_delayed`; it is.
  - "Effective at central" was replaced by probe results where they are 0: `west.tungsten.design_out`, `west.dy_magnet.design_out`.
  - Two cards said the node is reached by a `node:KR` cut. `node.KR.battery.share` is reached only through cascade (TC, TCf, R2w),
    since no retaliation set has `node:KR`.
  - `hbm_bond.bond_head.dom_start_yr` was said to lack a part spec; the part spec is in the config now (line 756).
  - `hbm_thin.A_ramp_q`'s pullforward point applies only under that variant, which is off.
- **Probes** (scripts in the session scratchpad: `inert.py` (China, one at a time at central), and the forks' `probeA2.py` (bwest,
  300 draws of the canonical config) and `probe_b.py` (one at a time)). Each parameter was swung low to high in the decisions'
  pairs: TC, TCf and R0 (analysis_plan.yaml lines 148, 155), with R4 for comparison.

## Counts
- Top 60: 27 flagged, 37 cards written, 0 parameters changed.
- **13 of the 27 flagged targets (21% of the top 60's value of information) cannot affect the plan's decisions:**
  - **Never read by the canonical configuration (5):**
    - `west.inp.supply_ratio0` (rank 10): `west_supply own_gate` reads `west.inp.supply_own` instead.
    - `west.yttrium.sub_cover` (24) and `west.yttrium.alpha` (70): `west_gas_inputs` is false and no retaliation set names yttrium.
    - `etch.service_loss` (20): `service_fade subsystems`; etch fades by its subsystem table.
    - `conv.ces_sigma` (79): `bottleneck_mode min`.
  - **Read, but on no path from TC, TCf or R0 (6):** `west.optics_module.sub_end_yr` (7) and `.resp_lag_q` (56) act in R4 only;
    `west.electronics.resp_lag_q` (12), `west.pv.resp_lag_q` (22), `west.electronics.sub_end_yr` (37) and
    `west.electronics.dc_share` (63) have no effect anywhere, because no decision pair cuts electronics or PV directly.
  - **No effect in 300 canonical draws under TC (2):** `west.germanium.design_out` (14), `west.faraday.resp_lag_q` (61).
- **`evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards`** (with no yields file, every
  block's yield is 1):

  | rank | block | score | value of information at stake | first parameters |
  |---|---|---|---|---|
  | 1 | West | 0.348 | 0.348 | west.optics_module.sub_end_yr, west.inp.supply_ratio0, west.electronics.resp_lag_q, west.germanium.design_out, west.src_flex_lag_q, west.pv.resp_lag_q, west.yttrium.sub_cover, west.faraday.sub_end_yr |
  | 2 | scanner service | 0.316 | 0.345 | litho.light_src.delta_q, svc.scanner_q1.setup_up.drift_q, ... |
  | 3 | HBM back end | 0.252 | 0.276 | hbm.bond.share_us, hbm_tsv.M0_rel, hbm_bond.tau_D_rel, hbm_bond.bond_head.dom_start_yr, ... |
  | 4 | process tools (etch, track) | 0.209 | 0.268 | etch.A_ramp_q, etch.headroom, etch.esc.delta_q, svc.etch.chamber.drift_q, etch.service_loss, ... |
  | 5 | chip stock | 0.141 | 0.152 | conv.fu.N_Z0_quarters.T2k, conv.N_Z0_quarters, conv.ces_sigma, conv.gamma |
  | 6 | other | 0.049 | 0.054 | reach.w.us.us_firm, reach.w.ally.remote |
  | 7 | fold | 0.040 | 0.066 | |
  | 8 | allies (leakage, certification) | 0.031 | 0.051 | |

  Without the cards the ranking is scanner service, etch, HBM, West (0.162), chip stock, allies, fold. With the cards West rises to
  first, carried by parameters of which 6 of its first 8 (all but `src_flex_lag_q` and `faraday.sub_end_yr`) have no route to the
  decisions (above). The cards are read: no block lists `needs_cards`.

## For Quinn
1. **The value-of-information ranking sends research to parameters the decisions never read** (13 of the 27, above). The West rows
   are members of the `west_adjust` copula group (rank correlation with its factor 0.64-0.68 in absolute value), and the plan's
   `conditional_on_factor` holds only `china_soften` fixed, so their value is most likely the factor's signal. `west.inp.supply_ratio0`,
   `west.electronics.dc_share` and `conv.ces_sigma` are in no copula group: false positives of a 95% permutation floor at 1,000 draws.
   `etch.service_loss` is in `china_soften` and still ranks 20th unread. Two ways out, both changes to the plan or to the machinery:
   add `west_adjust` to `conditional_on_factor`, and/or drop from the ranking rows the canonical configuration does not read. Until
   then the West campaign `evkit targets` ranks first should not be run as ranked.
2. **Notes or centrals that conflate two quantities** (each in its card's "For Quinn"):
   - `west.germanium.design_out`, `west.dy_magnet.design_out` and `west.tungsten.design_out`: each note says "share of use designed
     out", but the code applies the row to the unmet loss (and to the allied-node loss). `dy_magnet.design_out`'s evidence ("fans
     are already ferrite") is exposure that `dy_magnet.china_share` already counts.
   - `west.optics_module.design_out`: its B10 evidence is a baseline shift to co-packaged or linear-drive optics or copper, a change
     in use per unit like `q_growth`, not a redesign triggered by a cut.
   - `node.KR.battery.share`: "Korean and Japanese cell makers" in one node, with no `node.JP.battery`, so R3 does not reach
     Japanese cell makers.
   - `reach.w.us.us_firm`: the row and RT-SVC-01 measure the whole Chinese-owned fleet. The increment acts only on fabs outside
     744.6, because the US-person base is 0 where the pre-cut shares already remove the fabs it covers.
   - `reach.w.ally.remote`: the category is "remote servicing using US-origin software", but the weight is a share of all servicing.
     Allied remote servicing with no US content belongs to no category.
   - `hbm_bond.tau_D_rel`: collinear with the domestic delivery rows. It also absorbs every domestic penalty the model leaves out.
   - `hbm_depo.depo_kit.k`: scheduled kit replacement would put k above the range's top.
   - `src_flex_lag_q`: if queues bind, `src_flex` should be near 0, rather than the lag long.
   - Stale notes:
     - The nd_magnet notes say "cut only in R4".
     - The `electronics.supply_growth` and `sub_end_yr` notes say "used only with west_subtier".
   - Further one-line items are in the cards of `nd_magnet.soften_full_q`, `nd_magnet.design_lag_q`, `optics_module.design_lag_q`,
     `hbm_metro.sensor_module.omega_q` and `hbm_bond.bond_head.dom_start_yr`.
3. **Preflight and targets differ in what they flag:** `preflight` says "needs a definition card" only for the placeholder issue;
   `select_campaigns` penalises any issue. Here the two agree (all 27 are placeholders), but a counterfactual parameter with a sourced
   note would get the penalty without the verdict.
