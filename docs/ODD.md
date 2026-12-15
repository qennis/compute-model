# ODD protocol: the ChinaTalk compute model

(Code and folders keep the name MATCH.)

**Restructure (December 2026).** The text was checked against the code at 23332bf2. Three defaults changed and are described below:
- the West core (D-RS-C2-14);
- fleet wear consistent (D-RS-B4A-05);
- China's t=0 at end-2026 (D-RS-D1T-01).

The canonical run of the restructured model is pending canonical: the freeze registers the canonical run at the frozen sha (Sunday about 22:00 ET). Until then, the counts and figures said
to be "that run's" below are the pre-restructure run's.

Description of the model in the ODD format (Overview, Design concepts, Details; Grimm et al. 2006, 2010, 2020), adapted to a
stock-and-flow Monte Carlo model: the "entities" are fleets, part pools, chip stocks and supply inputs rather than individual agents.
It describes the model as run for the canonical results: the run named **Pre-restructure canonical** in `README.md`'s "The runs" table (`make
reproduce`; flags in the run's `config.yaml`, from `configs/toy.yaml`, block `phase6`; parameters in its `params_used.csv`). The text
was checked against the code and that run on 2026-11-17 (the counts and flags below are that run's). It started from the
re-derivation night's defaults of 2026-10-26/27 (docs/hillclimb/DECISIONS.md D-HC-41 to D-HC-47; `analysis_plan/deviations.yaml` D237 to D251;
`docs/reorg/FIX_LOG.md` FIX-076 to FIX-079; readings `docs/hillclimb/readings/MT.md`, `MT2.md`, `ST.md`). Every parameter named here
is in the parameter registry (`docs/ASSUMPTION_REGISTER.md`, generated from the database), with its distribution, grade and derivation.
History and the reasons for each choice: `docs/ASSUMPTIONS.md`, `docs/RUNLOG.md`, `analysis_plan/deviations.yaml`.

---

## 1. Purpose and patterns

**Purpose.** To estimate how far China's AI compute falls behind its own no-control path, relative to how far the West's falls behind
its own, if the MATCH Act (S. 4281, 119th Congress) is enacted and enforced, allowing for Chinese retaliation, allied alignment and
folds, Chinese reallocation of tools to AI lines, and the uncertainty in every input. The headline outcome is the **relative delay**:
China's delay in months less the West's, on installed compute, read at quarters since the cut (analysis plan, claim H1), reported by
China's response (reallocation policy) side by side, never averaged (D-HC-21), with the relative change in installed compute beside it
(D237). The model is a toy in the sense that most of its parameter rows rest on judgement: of the canonical run's 1,438 rows
(`params_used.csv`, graded in `evidence/tables/parameter_grades.csv`, context `main`), 995 are explicit judgements, 388 are graded
"none" (no graded evidence) and only 60 are grade A or B (A 19, B 41, C 729, D 261): its outputs are shares of draws of an explicit,
auditable model, not probabilities.

**Patterns the model is asked to reproduce** (validation, `validation/results/`):
- SMIC's advanced-node output kept rising under the 2022-26 US, Dutch and Japanese controls (growth 2023Q4-2025Q4 of 1.3-5x, B20);
- YMTC degraded but did not collapse after the October 2022 US-only cut (a first-year output loss of about 10%, no fall below the
  starting level);
- the April 2025 Chinese magnet licensing and the August 2023 gallium licensing produced no visible disruption of Western data-centre
  build-out (B3);
- the baseline's 2027 growth and composition of China's compute match the 2025-26 record (Epoch-based stock growth of about 12.5% a
  quarter; a non-domestic share of additions near half; research Q4/Q6).

## 2. Entities, state variables and scales

**Time.** Discrete quarterly steps from 2027Q1 to 2035Q4 (36 quarters; `horizon`; one sub-step a quarter). The cut begins at
`scenario.cut_start_q` quarters after 2027Q1 (-0.49 | 2 | 5.49, drawn uniform and rounded, so each start quarter from 2027Q1 to
2028Q2 has weight 1/6; FIX-079). Results are read at quarters since the cut (0-30).

**China block** (`model/china.py`).
- *Tool groups* g (logic chain: immersion scanners `litho`, `etch`, coater/developers `track`; HBM chain: `hbm_tsv`, `hbm_depo`, `hbm_bond`,
  `hbm_thin`, `hbm_metro`), each with Western (W) and domestic (D) vintages: installed tools N_g^v(t), running tools U_g^v(t) (limited by
  parts), new imports M_g(t), domestic additions A_g(t), and an import-year profile of the starting fleet (`litho_cn.vintage.*`).
  Vendor shares split each group's Western tools between levers (`model.tool_vendors: share`; e.g. `etch.us_vendor_share` 0.5 | 0.62 | 0.8).
- *Parts* p (light-source modules on US and Japanese levers, stage/optics, general spares, the Japanese subsystem of domestic scanners,
  photoresist, SiC rings, electrostatic chucks, RF generators, HBM kits): a shared pool Q_p(t), installed parts in age cohorts with a
  Weibull hazard (shape k_p, mean life), repair returns r_p, domestic supply a_p(t), imports m_p(t), and stock cover (`stock.cover_months`).
  The etch electrostatic chucks follow their tool's vendor (`model.esc_follow_vendors: true`, D240): a chuck in a Lam or AMAT chamber
  is on the US lever, on `etch.us_vendor_share` of the etch fleet, the rest on the Japanese lever (the rule before, one lever
  `etch.esc.lever` JP for every chuck, is the variant `esc_origin_lever`).
- *Leakage by class* (`model.leaky_cuts`). The US lever's denied flows leak by class (`model.leak_scope: class`, D239): whole tools at
  `scenario.cut_effectiveness.tool` (0.2 | 0.8 | 1, the share of the denied flow the cut stops), parts at `.part` (0.1 | 0.7 | 1) and
  OEM servicing at `.service` for texts without their own service key (S. 4281's M sets US servicing at 1.0, the denial in full,
  before the reach factor below). The record
  separates them: serial-numbered, vendor-installed tools leak almost nothing under a denial, parts move through brokers (rule before:
  `leak_goods`, one row for tools and parts, servicing not leaking). A mirror lever (NL, JP, KR, SG) leaks by class too
  (`model.ally_leak_scope: part`, D251): whole tools keep the lever's own leak row (`ally.leakage.<L>`, with `ally.imposed_extra.<L>`
  where imposed) and its grandfather window (`ally.leakage.window_q`, the 2023 Dutch delivery window of licensed scanners); parts leak
  for good at the US lever's class row `scenario.cut_effectiveness.part`, with no window; OEM servicing is denied in full from the lever's
  start (D248), before the reach factor below. A lever under C-A's own case-by-case licensing keeps its one row `ally.leakage_ca.<L>` for all three. The ground for
  the parts rule is consistency, not measurement: under the bill an allied spares denial (3(c)(2)(A)(ii); 3(c)(3)(A), (C); "component
  therefor", 3(g)(10)(A)) is the same instrument as the US spares denial, at the same covered facilities through the same channels, so
  it is read at the same row (adjudicator ADJ1); the window is a delivery lag of licensed tools, not a parts quantity, and the one parts
  denial on record (US, October 2022) had none. The leak of allied spares under a denial is unmeasured (none of the 2023-24 allied
  controls denied spares; block PL's customs flows show that they did not stop parts, not what a denial would leak), and the class
  row's wide judgement range carries it. The rules before are variants in the robustness set: `ally_leak_service` (D248: parts in the
  window too; 10.0 months against 7.4 at 16 quarters on the same draws, US holds, no reallocation), `ally_leak_all` (one row and one
  window for tools, parts and servicing) and `ally_leak_class` (parts and servicing at the class rows).
- *Servicing reach* (`model.service_reach: q8`, D198, D199; `model/reach.py`). No servicing or repair cut is applied in full: every
  servicing bite and the repair loss is multiplied by the lever's reach factor f = (R - B) / (1 - B), the share of the servicing a
  licence requirement with a denial policy covers beyond what is already withdrawn, by servicer category and legal layer (research Q8):
  the US lever's 3(c)(1) column, an imposed allied lever's 3(c)(3) column, a certified lever's own law's column (`china.simulate`'s
  cut set-up; `reach.py`). The rule before, no factor, is the variant `service_reach_broad`.
- *Service state* of each tool group: the cumulative drift of each scanner subsystem (Q1's 22 rows, `svc.scanner_q1.*`), corrected by
  Chinese servicers' cover (`service.<table>.cover*`), mapped to yield on each segment's yield curve (overlay, focus, CD; Q2's curves,
  `curve.*`) and to uptime; coarser tables for etch and the HBM groups. No floor on an unserviced tool's output (`model.fade_floor:
  none`); a floor `svc.<table>.floor` is read under `fade_floor: row` and reported as held-row slices (D244; section 4).
- *Fleet split* (`fleet_split`): each group's tools at AI-relevant fabs (SMIC's advanced lines, Huawei-linked fabs, CXMT; `fleet.*.ai_fab_share`)
  and the share of those on AI chips (`fleet.*.ai_use_share`), the rest of China's fleet (a donor pool), and excluded foreign-owned fabs.
- *Chips and compute*: chip output a quarter (the weaker of the logic and HBM chains, memory tiers), a chip stock by age cohort with
  physical loss (`conv.rho_phys`) and economic retirement on a logistic in age around `conv.life_econ_q` (`model.retire_mode: split`;
  stretched under scarcity by `conv.keep_share`, `scarce_life: china`), efficiency by cohort (`model.eta_mode: cohort`: each quarter's
  chips keep the efficiency they were made with), non-fab compute in five streams (licensed imports in one of two states, smuggled
  chips, a stockpile of foreign-made dies, compute rented abroad, and licence-free export-compliant cards, `model.compliant: stream`;
  `nonfab.*`; no lever of the bill reaches the compliant stream), power and shell P_Z(t) (a margin over the baseline's need,
  `conv.P_Z_margin`), and installed compute C_Z(t). When China is not power-bound C_Z = chips x compute per chip; when it is, power
  goes to the most efficient cohorts first (`china._best_first`), so C_Z = min(P_Z x eta_0, full-efficiency chips + the best-first
  tail); the form min(chips x compute per chip, P_Z x eta) is the `eta_mode: stock` branch. The two agree when China is not
  power-bound, which holds in every baseline (P_Z is a margin over the baseline's need). The headline stock is the frontier-usable stock (`model.stock_def: fu`, clusters of 2,000 accelerators or more,
  `fu_threshold: T2k`); the all-chips stock is reported beside it (`report_stock_all: headline`).
- *Commerce's remote-access rule, in both arms* (`model.rented_rule: drawn`, D287, D-HC-69). In the draws where `nonfab.rented.rule_u`
  < `nonfab.rented.rule_prob` (0.8 | 1 | 1, so about 3.5% of draws have no rule), the rule removes `nonfab.rented.rule_reach`
  (0.2 | 0.55 | 0.9) of the rented stream from its step (`rule_enact_q` + `cut_lag_q`) and runs off the leased pool that existed
  before it by cohort (`model.rented_runoff: mixed`: a grandfather or a wind-down branch on `nonfab.rented.runoff_gf_prob` and
  `nonfab.rented.wind_q`, `rented_wind_shape: linear`), in the baseline and every scenario alike. Operators also end leases at
  `nonfab.rented.termination_yr` a year in both arms (`rented_termination: true`, the lease drain). The bill's own lever on rented
  compute is `nonfab.rented.reach`, which composes with the rule as 1 - max. The US cap on licensed imports, `nonfab.licensed.cap`
  (a cumulative total, raised by a concession), binds both drawn licensed states (`model.licensed_cap: all`, FX11).
- *Demand response* (`model.demand_response: on`, block DR, D268, D273; scenario arm only, `china.demand_setup`). A lag
  (`nonfab.response.lag_q`) after China's own chip shortfall, Beijing lifts its rationing of licensed purchases in a share of draws
  that rises with the shortfall (and keeps it lifted, `licensed_lift: latch`), within the cap, and smuggled additions rise by
  `nonfab.smuggled.e_short` x the shortfall; together their extra never takes the stock above its baseline. Rented compute, the
  stockpile and the compliant cards do not respond.

**West block** (`model/west.py`, `west_mode: sites`).
- *The West core* (the default since D-RS-C2-14; `model/west_core.py`; `model.west_core: stockflow`, `west_core_paths: min`).
  West compute in H100e is, per draw and quarter, the minimum of two paths:
  - the power path: this block's energised power;
  - the chip-supply path: shipments through CoWoS / HBM / wafer gates, lagged, shared and retired.

  Under `west_core_power: anchored` (the default) the power path's end-2026 scale is set by `west.chip_margin` (grade C,
  judgement): every cohort's kW is scaled so the end-2026 stock needs (1 + chip_margin) x GW0. The end-2026 power
  (`west_core.gw0.us`) and kW per chip (`west_core.kw_per_b300e`) therefore cancel from compute, months and binding, exact to rounding (<= 3e-14 relative); GW0 sets
  only the reported GW lines (`installed_power`, `power_short`), kW only the diagnostics (D-RS-AL-01).

  Power binds in most draws from 2027Q4 on; at 2027Q1 supply binds in about three quarters (binding_power_share on the candidate grid: 0.26 at 2027Q1, 0.65 at 2027Q4, 0.84 at 2028Q4, 0.92 at 2030Q4).
  The build-out block's own compute is the named variant `west_core_buildout`. In the build-out block's sites gate the binding
  comparison is gate0 x P_W0 x min(site_gate_ratio, 1) (`model.west_binding_total: power`, D-RS-FIX2-01a). The core's supply path
  reads the West sales rows judged part by part, a registered judgement ratified by main for the freeze; Quinn to confirm or overrule (D-RS-PX1-09a, -09b). Its consequence:
  the non-NVIDIA part, 5% to 33% by year (about a third from 2024; 32% of the sales behind the end-2026 stock), rests on one B secondary.
- Finished data-centre sites and power sources (grid, gas, solar plus storage), built against a non-China gate that grows under a
  ceiling (`west.gate0`, `west.gate_growth`, `west.gate_ceiling`); a hardware layer (chips, optics, power electronics).
- *Inputs* j (transformers, electrical steel, Dy and NdFeB magnets, battery cells, electronics, PV; tungsten, HF, InP, germanium, isolator
  crystals, gallium, optical modules): stocks X_j(t), supply capacity, the Chinese share of supply (`west.<j>.china_share`), controls already
  in force (`pre_cut`), rerouting, outbidding, supply response, redesign and planned diversification, each with lags, and a time limit on how
  much of a cut can be made up (`soften_full_q`); allied supplier nodes (Japan, Korea, Taiwan, the EU, South-East Asia) with their own
  dependence on Chinese upstream material.
- *Non-Chinese supply capacity* of each input grows at least with the West's demand path (`model.west_supply_growth: demand`, D242):
  ratio_j x demand0_j x max((1 + `west.<j>.supply_growth`)^t, gate path(t)), so spare capacity keeps at least its t=0 share of demand
  (the rule before, growth at the placeholder supply_growth from t=0 demand, under which spare capacity vanished within about a year,
  is the variant `west_supply_absolute`).
- *Sub-tier shares, net* (`model.subtier_shares: net`, FIX-078). The Chinese shares of gallium, InP, germanium, Faraday isolator crystals
  and tungsten are effective shares E with the sub-tier included; where the allied nodes are read, E is split into a direct share
  D = max(0, (E - k) / (1 - k)) and the nodes' Chinese feed k = sum_n `node.<n>.<j>.share` x upstream (each node's upstream scaled by
  E / k where k > E), so that D + (1 - D) k = E: a cascading cut removes E, as the rows state, a cut without cascade only D (the rule
  before, the sub-tier counted twice, is the variant `subtier_additive`, outside the robustness set). HF, battery cells, electronics and
  Dy magnets are direct shares and unaffected.
- Under the variant `west_core_buildout` (the rule before D-RS-C2-14; the default's C_W is the West core's minimum of the two
  paths): West compute C_W(t) = hardware in service, limited by power, with compute per watt (1 + `west.perf_growth_q`)^t embodied in new
  hardware (`model.west_perf: embodied2`, the default since D309, D-HC-87; the mode is D356's). A ledger of vintages on the running peak
  of the West's level: a rise above the peak enters at that quarter's perf, a fall idles the stack pro rata across vintages, and a
  recovery to the prior peak restores the idled vintages at their own perf. China's gain is per cohort too, so the two sides' months
  are in one unit. The variant `west_perf_fleet` (the default from D252 to D309) applies the perf to the whole installed fleet, which
  changes no ratio and shortens the West's delay in months. The variant `west_perf_embodied` (D250's rule, the default from block MT2 to
  MT3) carries each quarter's net additions at that quarter's perf; it removes no compute when the West's level falls and books every
  recovery as new hardware, so a dip and recovery reads as a negative West delay (FE10-1).
- *v4 channels* (`model.west_v4`: optics, yttrium, power2, plus ai_board; `core.v4_cfg`, `core.v4_rows`). At simulate time `v4_cfg`
  merges each channel's lists and model settings into the configuration (`west.simulate`, `bwest`), so the written `config.yaml`
  is not the effective one: it shows `west_gas_inputs: false`, but the yttrium and power2 channels set it true, so the gas source's
  input (`gtpart`) is live in the canonical run (ADJ-51). `v4_rows` replaces `west.electronics.china_share` and `.dc_share`, the
  `west.optics_module.*` rows and the `west.yttrium.*` rows by their `.v4` twins in every West run, whatever the retaliation text,
  the truce collapse (TC) included; only the channels' retaliation additions (`core.v4_text`) are limited to the texts their rules
  name (R4 and texts based on it, the TC family).

**The US lever's reach** (re-derivation night, 2026-10-27; docs/hillclimb/readings/ST.md, SC.md). The US lever (scenario key `US`,
cut at `t.us_rule`) reaches the tools of US firms wherever they are built (`etch.us_vendor_share`, the HBM groups' `share_us` rows),
with their servicing. This is S. 4281 3(c)(1)(B)'s reach at covered facilities, where the AI subfleet and its fabs' other lines sit.
Countrywide, 3(c)(1)(A) reaches only covered equipment "produced in the United States" (House substitute 3(f)(1)(A): "United
States-origin"); US-firm tools built in Singapore or Malaysia (2025 customs: 89-95% of US-firm etch and deposition imports) reach
non-covered fabs only through the allied-supplier track (3(c)(2)-(3)) or BIS's own authority. Because a group's fleet is one pool,
the model applies the covered-facility reach fleet-wide and so overstates the day-150 cut on the non-covered part of the donor pool.
Measured (1,000 paired draws): moving the US-firm-abroad share onto the Singapore lever changes the headline median by at most 0.02
months; leaving it uncut even at the AI fabs, an outer bound, by at most 0.2 months.

**Scenario state.** The allied levers (US, NL, JP, and KR and SG for the HBM bonders under `hbm_kr_sg`; JPX, Japanese ArF
photoresist to covered facilities, which takes Japan's filing and keys under `model.resist: bill`, D-HC-49, as an "applicable item"
under S. 4281 3(c)(3)(C) and 3(g)(3); plus a companion not in the bill: CHIPS) with leakage by class (above), the allies'
certification route (`model.cert_scenario`: C-B-slow for every ally by default, S. 4281's own reading, the (c)(3) rules imposed on
the allies' items with no statutory date; C-B-fast, SA 6691's timing, C-A, C-B-partial and C-none reported beside it), fold and
ally-fold events (`fold_timing: mixture` of a fast and a slow mode); retaliation levels (R0..R4, truce collapse TC/TCf) with depth,
cascade to allied nodes and easing; reallocation policy (none, mix, floor, full). The resist cut, like servicing, applies to the
whole Chinese-owned immersion fleet (`resist_reach: fleet`; variant resist_facility, covered facilities only).
**Sunset.** The model block sets `model.sunset: true`, but a scenario's own `sunset` key overrides it (`core.cut_window`), and every
allied text in the canonical `phase6` block sets `sunset: false` (M and S4281) or inherits it through `base` (`model/phase2.py`), so
the canonical headline runs with no sunset (the controls never lapse); the flag's value on its own is misleading. Only the phase-2
block's House-substitute and H.R. 8170 texts have lapsing-sunset versions.
**Late certification is inert under the canonical route.** `model.late_cert: deadline` would count a late ally as imposed from the
deadline, but under C-B (the canonical C-B-slow for every mirror lever) `cert.apply` drops the `impose_q:<L>` and `deadline_q:<L>`
keys of every switched lever, so `late_cert` has no effect there; the robustness spec `late_cert_lagged` (`late_cert: imposed`) is
therefore the default again where no scenario sets `imposed:<L>` or `cert_fixed` itself (measured: 0.00 change at every quarter;
ADJ-53).

**Stockpiling** (D-HC-49, on by default; the bill itself expects it, 3(c)(4)): between enactment and the US rules (window
`t.us_rule`) China buys ahead the share of each tool group's and part's imports the cut will remove, at
min(`surge.multiple`, `surge.delivery_cap`) times the baseline pace for tools and `surge.parts.multiple` for parts, delivered the
step before the cut (`model.surge`, `surge_scope cut`, `surge_window us_rule`, `surge_parts own`); and a share
`import.pullforward_share` of today's import pace is buying ahead of controls already in force that runs off over
`import.pullforward_decay_q` quarters, cut or no cut (`model.pullforward`). The record shows little buying ahead in past control
windows (the pre-registered import backtest, docs/hillclimb/readings/BX.md; block STK), so the multiples' centrals are near 1.

## 3. Process overview and scheduling

For each draw (a joint sample of every ranged parameter) the model runs the **baseline** (no new controls; the controls in force on
12 October 2026) and then each **scenario pair** (allied scenario x retaliation) on the same draw (common random numbers). Within a run,
each quarter, in order:
1. *China tools.* New imports arrive (baseline pace less the lever's cut, net of the tool class's leakage and of service already
   withdrawn; vendor shares by lever), and join the working fleet after the import-qualification lag (`import_qual: pipeline`);
   domestic tools arrive after their response lag and qualification lag.
2. *Parts.* Failures by age cohort scale with the group's utilisation; repairs return; arrivals (imports net of the part class's
   leakage, domestic supply, repair) go first to tools down for a non-poolable failure, then to dedicated spares and the pool; running
   tools U = min over part slots. Each part follows its lever (the etch chucks their tool vendor's). Which utilisation each pool
   wears at is `model.fleet_wear: consistent` (D-RS-B4A-05, ruled the default by main, D-RS-B4A-05a; against anchored_v1 it moves the headline -0.07 / -0.40 months (q16 / q28, paired median)). The AI subfleet wears at its own utilisation. The rest wears at its
   single output, the same one its cost uses, anchored on reported fab utilisation (`fleet.rest.headroom`). The slices are
   `fleet_wear_anchored_v1`, `fleet_wear_by_group` and `fleet_wear_shared`; shared is known wrong in mechanism (D-RS-B4W-01).
3. *Service fade.* For each lever whose servicing is cut, each subsystem's drift accumulates (the rows drawn on the drift copula,
   section 4; the reference coupling U r t on the loop-dependent rows, and the rows that age with use drifting at their rate times
   the scanner's use relative to its use at the cut, `model.ageing_basis: pulses`, D259; the set-up event row lambda x (-ln(1 - v x p)), `model.setup_loss: share`,
   D256, equal to lambda v p only for small v p; the rows on one curved channel combined as (1 - w) x their sum + w x their root sum
   of squares on the curve, `model.drift_combine: drawn`, block LB), each bite scaled by the servicing reach factor; Chinese
   correction applies; yield on each segment's curve and uptime give each tool group's throughput multiplier. Size (D-RS-GRID-43
   AN-08, D-RS-INT-FADE-a; pending canonical):
   - The continuous fade (`model.service_mode: decay`, uncalibrated where it matters) is 38-47% of the q16 headline median and
     37-40% at q28: 38% / 37% is the paired median (seed 1 x 300, relative only; D-RS-GRID-43a); 47% / 40% is the difference of medians on the grid (fade_none twin).
   - The discrete form is a floor only early: +0.14 months at q16 and +1.45 at q28 against no fade.
4. *Reallocation* (policy): product mix, parts and consumables, whole tools and servicers move from the rest to the AI subfleet,
   each within its reach, lag, ramp and ceiling, never above the AI subfleet's own baseline. Idle tools are a further channel off in
   the canonical run (`model.idle_tools: false`, `china.allocate`). (In step 6 below, the scarcity stretch's extra chips are held
   like the response's: `model.scarce_life_held: true`, D-RS-FIX2-03a; false keeps the rule before.)
5. *Chips.* Each group's capacity in chips a quarter; chip output is the bottleneck (`min`; `ces` and `yield` as structural variants);
   HBM shortfalls shift chips to capacity-tier memory at a discount.
6. *Chip stock and compute.* Additions (domestic chips plus the five non-fab streams; the remote-access rule's cut of the rented
   stream and run-off of the leased pool, and the lease drain, in both arms; the licensed cap; in a scenario the demand response and
   the chip lever's reach where a companion scenario sets it), retirement by age (kept longer under scarcity), efficiency by cohort,
   power (best-first over cohorts when power binds); installed compute C_Z.
7. *West.* Orders against the gate and supply capacity (growing at least with demand); the retaliation cut on each input and allied
   node, its depth a total share of the pre-control flow (`model.retal_depth: total`, FIX-077: on the supply the live control leaves,
   depth_eff = max(0, depth - pre_cut) / (1 - pre_cut), so the total withheld is max(depth, pre_cut); the allied nodes' cascade reads the
   same netted depth, `model.node_depth: net`, FIX-080, as the nodes' feed is today's flow under the same control (variant
   `node_depth_stated`); the rule before, the depth applied again on top of pre_cut, is the variant `retal_depth_increment`); under the truce collapse
   each input reads its group's depth (section 7); stocks, rerouting, outbidding, response and redesign within the time limit; sites,
   power and hardware built; West compute C_W with compute per watt on the whole fleet (D252).
After the run: **delay** in months on each side, delay(t) = t - t' with the baseline's compute at t' equal to the scenario's at t
(`phase2.lag`): t' is found on the baseline's path, log-linear between quarters (walking back from t where the scenario is below the
baseline, forward where above); both paths are first shifted by the baseline's falls (`model.lag_basis: falls_out`, FX13: a quarter
in which the baseline falls, as when the remote-access rule removes leased compute, is carried at its last rise, so a fall in both
arms does not read as months); a level the baseline never showed is dated before the start at the baseline's early growth (the larger
of its first year's and the whole run's) and flagged censored, and one above its end at its last year's growth; delays are clipped at
+/- 80 quarters (`CAP_Q`). The relative delay is China's less the West's. Beside it, from the same draws, the **relative change in
installed compute**, relative_compute_pct = 100 x (1 - (C_Z^S / C_Z^0) / (C_W^S / C_W^0)), and on each relative-delay row the share of
draws whose sign disagrees with it (`share_sign_disagree`; D237): months convert each side's proportional loss at its own baseline
growth rate, which wide judgement rows set, and the compute measure does not depend on them. Reported at quarters since the cut, as
quantiles over draws and shares over thresholds, per pair, policy and slice (analysis plan).

## 4. Design concepts

- **Basic principles.** Leontief production (a group, a chain or a site is limited by its scarcest input), stock and flow accounting with
  conservation (parts never negative; running tools never above installed), and relative measurement (each side against its own baseline,
  so absolute units cancel: most quantities are normalised).
- **Emergence.** Which group binds, whether China is chip- or power-bound, whether retaliation matters and how long the donor pool lasts are
  outcomes of each draw, not assumptions (overnight-loop rule: regimes are outcomes).
- **Adaptation.** Rule-based, not optimising: domestic substitution responds to the import shortfall with a rate and a lag; reallocation
  follows the scenario's policy; the West's softeners follow fixed rules within a time limit. No agent forms expectations.
- **Objectives, learning, prediction, sensing.** None: there are no decision-making agents. Executive folds, ally folds and concessions are
  drawn events (probabilities and timing as parameters), coupled to retaliation severity by a common factor.
- **Interaction.** Between China's AI subfleet and the rest (the donor pool); between the US lever and the allied levers (certification,
  leakage by class, folds); between China's retaliation and the West's allied supplier nodes (cascade).
- **Stochasticity.** Parameter uncertainty only. In the restructure's grid there are 10,000 joint draws: seeds 1-5 x 2,000 on the
  shared draw index (`draws/`), and draw i of seed s is the same draw for every row. The canonical run's count is pending canonical.
  In the pre-restructure headline: 1,000 joint draws (seed 1) of the 1,189 ranged rows among the
  canonical run's 1,438 (`params_used.csv`). Each ranged parameter is drawn Beta-PERT (lambda 4) with its mode at the stated central when the central is off the
  range's midpoint, uniform when it is at the midpoint (an event draw, `*.u`, always uniform), triangular with the mode at the central
  for the drift, deviation, set-up, coupling and yield-curve rows and the fold's two timing modes (`stochastic.triangular`), and split
  triangular for the two drift-severity rows (`svc.severity.scanner`, `.process`; `stochastic.split`) (`stochastic.distribution:
  pert`; Quinn's decision 6, D136; variant `draws_uniform`): 894 PERT, 168 uniform, 125 triangular, 2 split triangular (`core.family`
  on the canonical run's rows and config). One row is
  drawn uniform whatever its central: the cut's start, `scenario.cut_start_q`, whose range was built to give every start quarter equal
  weight (`stochastic.uniform`, read under `model.cut_start_draw: uniform`; FIX-079; the variant `cut_start_pert` draws differently
  from the base and stays outside the robustness set). The scanner and process-tool drift rows (`svc.*.drift_q`) keep their own
  triangular marginals on Q1's ranges and move together through a one-factor Gaussian copula per mechanism (`model.drift_draws:
  copula`, D246): the factor is the quantile of `svc.severity.<scanner|process>`, the correlation `model.drift_corr` 0.5, since one
  team and one method made all 22 estimates and their errors move together, while no source pins the correlation (0 is the phase-6
  rule, the variant `drift_independent`; 1 is `drift_comonotone`; D238's common severity scheme, table central x `svc.<table>.<sub>.dev`
  x severity, clipped to the row's range, is the variant `drift_common`: it kept several rows below their stated highs); the coupling
  term is unchanged. Four further groups of parameters move together through one-factor Gaussian copulas (`stochastic.common`:
  west_adjust, china_soften, ally, fold; each group's correlation is itself a drawn row, `sample.<group>.corr`), and the truce
  collapse's group depth rows (`retal.TC.depth.metals`, `.ree`, `.cells`) take `retal.TC.depth`'s quantile, each mapped through its own
  range (`model.tc_depth_draw: comonotonic`, FIX-051); everything else is drawn independently. The ranges are read as subjective
  distributions: shares of draws are probabilities under those distributions and no more. Each parameter has its own random stream
  keyed by its name, so draws line up across configs and variants. Part failures are expected values (a stochastic failure mode exists,
  off). The Morris and Sobol screens map their unit-cube designs through each row's own family, copula and ties (D249). The set-up
  probability p and SMIC's operating point are **slices**, never drawn or averaged; so are the held-row slices (`held_slices`: the
  canonical draws re-run with `etch.headroom` held at 0.75 / 1.0 / 1.3, etch binding, balanced or lithography binding at t=0, and with
  the scanner fade's floor `svc.scanner_q1.floor` at 0 / 0.3 / 0.6, the lead slice 0) and the truce-collapse depth slices
  (`depth_slices`: `retal.TC.depth` with the rare-earth row held at 0.5 / 0.75 / 0.9).
- **Collectives.** Fleets, chains and supplier nodes are aggregates; nothing is tracked by firm except the fleet split's fab shares.
- **Observation.** Delays in months on installed compute (headline), on compute in use under two use-share readings (beside it), China's own
  delay, the rest's output loss, the binding group and stage, and event indicators per draw; the relative change in installed compute and
  the sign-disagreement share beside every headline row (D237); the headline by third of China's common response factor
  (`sample.china_soften.factor`: weak, middle and strong, no probability on the thirds; `response_strength5.csv`); summarised as quantiles
  and exceedance shares per scenario pair, policy, certification route and slice, never averaged across structural variants, policies or
  slices.

## 5. Initialisation

At the start of 2027Q1 (end-2026, D-RS-D1T-01), the Chinese-owned immersion fleet is `litho.N_W0`, 325 | 390 | 445. The central
is CTS's 343 at 2026Q1 plus 47. The ends come from lane PX2's bracket 328 | 377 | 444 (D-RS-PX2-05), built from customs and ASML's
figures with an owner-share judgement by period and a +/-25% method error. The lane's own central is 377 against the kept 390 (like
for like -0.13 / -0.29 months at q16 / q28). The fleet comes with its import-year profile, `litho_cn.vintage.*`, which mixes counts
(D-RS-PX2-05 item 4 as corrected by D-RS-PX2-06):
- 2016, 2019-21 and 2025: CTS's Chinese-owned counts;
- 2026: CTS's 11 plus 47;
- 2022-24: all imports to China, an upper bound.

Then: other groups relative to litho with their headrooms (`etch.headroom` 0.45 | 0.75 | 1.6
among them), the working fleet less the imports still in the qualification pipeline at t = 0 (`model.import_backlog: once`, FIX-046:
the pipeline's backlog is part of `N_W0`, not added to it); part ages from the tools' ages and the parts' renewal distributions; spare
stocks of each part's own `<part>.cover_months` of consumption where the part has the row (wheel blades, resist), else
`stock.cover_months` x `cover_scale` (`model.consumable_cover: own`, D226; `core.cover_months`); the
chip stock as `conv.N_Z0_quarters` quarters of t = 0 output (the frontier-usable stock's own row `conv.fu.N_Z0_quarters.<T>` under
`stock_def: fu`; dated end-2026 since D-RS-D1T-01, central 14.2), acquired at a rate that grew by `conv.stock_growth_q` a quarter, so most of it is recent (`model.stock_age: young`;
variant `stock_even`, spread evenly over ages), plus the licence-free compliant cards bought in 2025-26 (`conv.compliant_stock0`,
`model.compliant_stock0: in`, its frontier-usable share `nonfab.compliant.fu_share.<T>`) and the leased pool rented abroad
(`stock_scope: with_offshore`); the West's installed base and hardware ages from past growth; input stocks in months of
use. Controls already in force (US service withdrawn since 2022, `logic.pre_cut.US`; Chinese mineral controls, `west.<j>.pre_cut`) are
in the baseline. China's starting stock is split by source on `levels.stock0_share` (61 / 27 / 12): Q4's composition. NVIDIA's
filed H200 dollars and Cambricon's filed Q3 2026 would give 60 / 26 / 14, but the H200 units rest on one price source, so they are
context only and the ranges were widened instead (D-RS-S0-02f); grade capped D, since Huawei's 2026H2 and 2026 smuggling have no
primary source.

## 6. Input data

No time series drives the model during a run. Its inputs are the parameter rows, each generated from a derivation over the evidence
table (`evidence/tables/derivations.csv`; of the canonical run's 1,438 rows, 331 transformations of evidence, 109 bounded, 995 explicit
judgements with their reasons, 2 definitional constants and 1 scenario definition; the rows were re-derived against the corpus pulled on
2026-10-26 on the night of D-HC-41 and D-HC-42, the expert questionnaire retired) and the scenario definitions in the config, which follow
the bill texts archived in `raw/bills/` (evidence collection TEXT_DIFF; its legacy table is `docs/history/TEXT_DIFF.csv`). The baseline
import paces come from customs data (`trade_data/`, raw responses in `raw/trade/`), the scanner fade from research Q1, the yield curves
from research Q2.

## 7. Submodels

| Submodel | Where | Equations and rules (summary) | Main parameters |
|---|---|---|---|
| Tool flows | `china._groups` | M_g(t|S) = M_g0(t)(1 - c_A eff), net of leakage by class (tools at `.tool`; a mirror lever's tools at its own row and window), vendor shares and pre-cut service; A_g(t|S) = A_g0 + alpha_g (M_g0 - M_g)(t - delta_g); domestic tools count at `tau_D_rel` after `qual_lag_q`; the AI subfleet's share of imports joins the working fleet after `fleet.import_qual_lag_q` (`import_qual_scope: ai`, Q5); HBM back-end imports follow the line's build-out (D277); stockpiling surge and pull-forward (D-HC-49) | `*.M0`, `*.M0_rel`, `*.alpha_tool`, `*.delta_tool_q`, `scenario.cut_effectiveness.*`, `ally.leakage.*` |
| Parts and cohorts | `china._parts`, `_step_cohort`, `ally_leak_class` | Weibull failures per age bin scaled by utilisation; repair returns r_p (cut-dependent: r_keep); order-up-to imports in the baseline replayed under a cut, net of the part class's leakage (US and mirror levers at `scenario.cut_effectiveness.part`, no window); chucks on their tool vendor's lever; consumables as flows; spares at t = 0 from the part's own `<part>.cover_months` where it has one, else `stock.cover_months` x cover_scale (`consumable_cover: own`, D226) | `*.k`, `*.mean_yr`, `*.r`, `*.r_keep`, `*.pi`, `<part>.cover_months`, `stock.cover_months`, `etch.us_vendor_share` |
| Service fade | `china.drift_rate`, `on_curve`, `core.drift_copula` | drift per subsystem (triangular rows on a one-factor Gaussian copula per mechanism, factor `svc.severity.*`, correlation 0.5), reference coupling U r t, ageing with use (D259), set-up event lambda (-ln(1 - v p)) (D256); rows on a curved channel combined between sum and root sum of squares (`drift_combine: drawn`); yield exp(-ln2 (Delta/Delta50)^beta) per segment and channel, the AI subfleet on the logic curve alone (`front_end_split: split`: CXMT's scanners drop out of the logic chain; the curve rows also shape the rest); uptime not node-scaled; every servicing and repair bite x the reach factor (R - B)/(1 - B) (`service_reach: q8`, D198); mirror levers' servicing denied from their start | `svc.scanner_q1.*`, `svc.severity.*`, `curve.*`, `service.*.cover*`, `svc.*.recal` |
| Reallocation | `china.realloc_policy`, `_reached`, `allocate` | channels in order with reach, lag/ramp, ceiling (idle tools off, `idle_tools: false`); never above the AI subfleet's baseline; cost to the rest | `realloc.*`, `fleet.*` |
| Chips and compute | `china._chain_output`, `_bottleneck`, `simulate` | capacity in chips per group; min / CES / yield bottleneck; memory tiers; frontier-usable stock by age; physical loss plus economic retirement with scarcity extension; five non-fab streams (compliant cards included); the remote-access rule and lease drain in both arms, the licensed cap in both licensed states, the demand response in scenarios (`demand_setup`); efficiency by cohort; C = chips x compute/chip, or under a power limit min(P x eta_0, full-efficiency chips + best-first tail over cohorts) | `conv.*`, `hbm.*`, `mem.*`, `nonfab.*` |
| West supply | `west._sites`, `_gate_path`, `_retaliation`, `core.subtier_rows` | orders against gate and capacity (non-Chinese capacity growing at least with demand); cut on the Chinese share after pre-cut and rerouting (rerouting ramps in on a per-input clock, `west.reroute_clock`, lag and ramp rows `west.<j>.reroute_lag_q` / `reroute_q`, D360; `west_reroute_instant` the rule before), depth as a total of the pre-control flow (max(0, depth - pre_cut) / (1 - pre_cut)); sub-tier shares net of the nodes' Chinese feed; under TC each input at its group's depth (gallium and germanium `retal.TC.depth.metals` 0.15 \| 0.75 \| 1; Dy and Nd magnets and Faraday crystals `.ree` 0.25 \| 0.75 \| 1; finished cells their own `.cells` 0 \| 0.1 \| 0.5, D241, since China's only finished-cell control, MOFCOM Ann. 58, covered cells far above data-centre LFP and was suspended; the rest `retal.TC.depth` 0.15 \| 0.75 \| 1 (D-HC-48)); stocks; response, redesign and outbidding within soften_full_q; nodes and cascade; sites, power, hardware; compute per watt on the whole fleet (D252) | `west.*`, `node.*`, `retal.*` |
| Scenarios | `scenarios.run_scenarios`, `phase2` | allied x retaliation pairs from the config blocks; certification route per ally; fold and ally-fold events drawn per draw; delays computed by `phase2.lag`, relative compute beside them | `scenario.*`, `fold.*`, `allyfold.*`, `concession.*`, `cert.*` |

Structural alternatives are flags with the rule before kept as a named variant (`configs/toy.yaml`, `variants`: 345 of them in the
canonical run's config); the robustness step runs 165 of them (166 specs with the default) (`phase6.specs` and the analysis plan's robustness_rule.specs; D110 on the 30 dropped in phase 4, then
D245, D247, D250 and D251 (D252 reverted D250's default; `west_perf_embodied` stays in the set) for the re-derivation night's old rules: `drift_independent`, `drift_common`, `drift_comonotone`, `leak_goods`,
`esc_origin_lever`, `tc_cells_shared`, `west_supply_absolute`, `retal_depth_increment`, `west_perf_fleet`, `west_perf_embodied`,
`ally_leak_all`, `ally_leak_service`, `ally_leak_class`). Named variants outside the set: `subtier_additive` (FIX-078), `node_depth_stated` (FIX-080), `cut_start_pert`
(FIX-079) and the two other sampling rules `draws_midpoint_pert` and `draws_log_wide` (their draws differ from the base's),
and `fade_floor_row` (reported as the held-row slices). The canonical `chip_growth_hbm` is `logic` (D243); the rule before,
`chip_growth_hbm_all`, is a variant in the robustness set.

**Further canonical mechanisms** (in the code and the canonical config, each with its rule before as a variant; the summaries above
name them only in passing). In `model/china.py`:
- *Ageing with use* (`model.ageing_basis: pulses`, D259; `ageing_use`): the rows in `china.ageing.rows` (lens compaction is
  dose-driven) drift at their rate times the scanner's use relative to its use at the cut, not by calendar time (variant
  `ageing_calendar`).
- *Drift rows combined between sum and RSS* (`model.drift_combine: drawn`, block LB; `combine_rows`): a curved channel's drift is
  (1 - w) x the rows' sum + w x their root sum of squares on the curve, w = `svc.drift_combine` (variant `drift_combine_sum`).
- *Import backlog* (`model.import_backlog: once`, FIX-046; `import_backlog`): imports still in the qualification pipeline at t = 0 are
  part of `N_W0`, so the working fleet at t = 0 is `N_W0` less that backlog and each tool enters production once.
- *HBM import build-out* (`model.hbm_import_pace: buildout`, D277; `buildout_on`, `buildout_pace`): the HBM back-end groups' baseline
  Western imports follow the chain's drawn capacity path (variant `hbm_import_flat`).
- *`hbm_beta: none`* (`hbm_beta_read`): the HBM groups' capacity does not read the logic scanners' shortfall (variant `hbm_beta_logic`).
- *RF-generator domestic pace* (`model.rf_ramp: pace`; `dom_pace_on`): the etch RF generators' domestic share of replacements moves at
  a drawn pace in share points a year; other parts keep the endpoint ramp (variant `rf_ramp_endpoints`).
- *Near split* (`model.near_split: split`, block TIDY; `near_cxmt_share`): CXMT's commodity DRAM is taken out of the logic chain's
  "near" pool (the AI fabs' other products), as `front_end_split: split` takes CXMT's scanners out of the logic chain.
- *Near need* (`model.near_need: logic`, FIX-086, D301; the split dict's `s_ai`): under the near split, the AI subfleet the reallocation
  fills on the logic chain is CXMT-free too, s x (1 - h), the base its near donors are on; under mix this leaves the AI subfleet's
  reallocated output at the pooled rule's while CXMT's near tools stay put (variant `near_need_pool`, the rule before: the need on the
  whole s against CXMT-free donors). The gross idle pool (`idle_pool: gross`, variant `idle_tools_gross`), idle x fab, is put on the
  same base, scaled by s_ai / s (FIX-086b, D305), so under that variant the idle channel's top-up is the rule before FIX-086's.
- *Import qualification for the AI subfleet only* (`model.import_qual_scope: ai`, Q5; `ai_import_share`): the qualification lag
  applies to the AI subfleet's share of new Western imports, not to every import (variant `import_qual_all`).
