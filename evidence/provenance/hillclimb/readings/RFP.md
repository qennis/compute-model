# Block RFP (convergence round 3, 2026-11-02): the domestic RF-generator share on a drawn pace (D278)

Brief: docs/hillclimb/briefs/RFP.md. Source findings: ETR mechanism finding 2 (docs/hillclimb/readings/ETR.md), HIP's assessment
("RF ramp", docs/hillclimb/readings/HIP.md on hc-hip). Row files: docs/hillclimb/rederive/RFP/proposals.csv, verdicts.csv.

## The rule (model.rf_ramp)
- **pace (default)** (`china.dom_pace_on`, `china.dom_pace_share`; used in `china._parts` and `bchina._part_static`, so the kernel
  reads the same paths): a part with a `<part>.dom_pace` row holds dom_share0 until dom_start_yr, then moves toward dom_share_end at
  dom_pace share a year and is held there: share0 + sign(gap) x min(|gap|, pace x max(0, year - start)), gap = share_end - share0
  (where a draw puts the end below the start the share falls at the pace to it; with the end above, this is HIP's
  min(share_end, share0 + pace x (year - start))). Its dom_end_yr is unread (`core.unread_rows`).
- **endpoints** (variant `rf_ramp_endpoints`, the rule before; also a config without the key: the SMIC/YMTC backtests):
  core.ramp(year, dom_start_yr, dom_end_yr, dom_share0, dom_share_end) for every part; dom_pace unread.
- The share is the baseline ordering policy's (no cut): `_step_cohort` / `_receive_flow` order a = dom_share x max(0, failures -
  repairs) domestically, the rest imported; the faster response to a cut stays in `<part>.alpha` / `delta_q`.

## Where it applies, and the candidates left
The ramp's callers: `china._parts` / `bchina._part_static` (every part's dom_share), plus unrelated uses (group A ramps, memory and
conversion shares, the West's sub_cover), which are not domestic-share ramps of a part. Of the parts, only **etch.rf_gen** has a record
that measures a pace, so only it has a dom_pace row. Candidates (they keep the endpoint ramp; implied central slope; what record a
pace row would need):
- `etch.sic_ring` (0.02 -> 0.25, 2027-2031: about 6 points a year): two dated shares of qualified 12-inch solid-SiC etch rings in
  China (today: Zhenbao about 1% of CVD-SiC parts in 2024, P8EV-001/002; 18.3% of all CVD-SiC parts in 2022, mostly coated graphite,
  B12-071), or a maker's ring shipments to Western chambers by year.
- `etch.esc` (0 -> 0.1, 2028-2031: about 3 points a year): domestic ESC deliveries to Western etch chambers by year against the
  fleet's replacements (today: Kema about ten by end-2024, P1A-039; qualification 2-3 years, P1A-008; U-Precision batch sales 2026).
- `litho.resist` (0.01 -> 0.3, 2027-2031: about 7 points a year): ArF/ArFi resist localisation share at two dated points (today:
  below 1%, RMISS-029; Red Avenue's ArF revenue +800% in 2025, revenue not share).
- `hbm_thin.wheel_blade`, `hbm_tsv.chamber_kit`, `hbm_depo.depo_kit`, `hbm_bond.bond_head`, `hbm_metro.sensor_module`,
  `litho.light_src`, `litho.stage_optics`, `litho.gen_spares`, `litho.dom_jp_part` (share0 0, end central 0: no slope at the
  centrals, up to 50 points a year at the corners): any dated domestic share of the part on Western tools.
A part gets the pace form by adding its dom_pace row (no code change).

## The new row (verified by Fable 5.1: amend, values unchanged)
`etch.rf_gen.dom_pace` 0 | 0.025 | 0.08 (share a year; judgement; grade C; params/hillclimb_rfp.csv). The record: all-market
domestic share 1-5% (2021Q1, P1A-021/P1S-003) to under 12% (2024, P1A-010-n1; RETR-016's reply), 2-4 points a year and upper readings
that include the 2022 forced step; flat in 2025 (RETR-016, RCN2-030, A); the fab-side replacement line on Western tools RMB 1.46m /
3.84m / 2.89m / 1.60m 2022-25H1 (RERF-002, A), not growing although OEM spares were already denied (RERF-001); Piotech's captive
share about 4 points a year before the controls (RCN2-019, A). Low 0 the replacement channel's own record; central below the
all-market readings (requalification per tool model); high twice the captive pre-control pace. The endpoint form implied 12 points a
year at its centrals. At the centrals the share reaches 0.23 by 2035Q4 (0.5 by 2031 before).
Verifier's corrections (applied): the 1-5% is Xinmou/Minsheng's (P1A-021, P1S-003), not P1S-005's source; OEM spares denied is
RERF-001, not RET-008; RF generators were batch-delivered from 2021 (matchers 2020H2); Piotech's >50% RF localisation in 2023
(prospectus p. 1-1-144, not ingested) is the cut response, not this pace. Points for the lead: (a) etch.rf_gen.dom_share0's note
says RMB 1.28m for the 2024 replacement line where RERF-002 says 2.89m (stale number in a neighbouring note); (b) Piotech's 2023
figure is worth ingesting for alpha / delta_q; (c) P1S-005's value_text carries a figure its source does not (quote pass); (d) the
verifier's reason estimates the 2022 market at about RMB 5.3bn from Hengyunchang's "roughly 3%" share, a derived figure; the high
could be widened to 0.10 if the baseline is read as including further forcing (verifier's option, not taken).

## Identity and tests
Under rf_ramp_endpoints the scalar, batch and kernel outputs (baseline and M-full, centrals and a drawn set, bseries pairs) equal the
code before the change byte for byte. tests/test_rfp.py (9): registration (flag, variant, specs, sides, BESIDE_SPECS, chain, changes
list, row values, unread rows both ways, no-key fallback); the variant reads none of the new row and every part keeps core.ramp;
the pace form, its reduction to the ramp where the pace is set to the ramp's slope, the falling case, dom_end_yr unread; direction
(fewer domestic replacements, more imports at stake); batch = per-draw (both rules) and the batch share paths equal the per-draw
ones; kernel = numpy (both rules). Chain and old-rule lists updated in test_fx13, test_phase8b_chain, test_phase8_stb,
test_phase8b_svc, test_drift_combine, test_front_end_split, test_mem_value, test_near_split, test_hip; replication snapshot regenerated. Merged onto main d5302e7d (D277, HIP): RFP is the chain's last step on the default, after HIP's own step (chain8b_hip: rf_ramp endpoints); every earlier step and pre_hc49 carry hbm_import_pace flat and rf_ramp endpoints; identity under the variant rechecked on the merged code (scalar, batch, kernel, 40-draw ensemble: byte for byte).

## Toy effects (1,000 draws, seed 1, TC, 16 quarters; endpoints -> pace)
Relative delay median none 9.37 -> 9.38, mix 1.04 -> 1.06, full 0.00 -> 0.00; p5 2.97 / -0.40 / -1.25 unchanged; p95 none
15.92 -> 15.96, mix and full unchanged (8.19, 1.83). Draws changed: none 10.6%, mix 18.4%, full 0.4%. Etch binding at quarter 16 of the
run under the cut none 5.6% -> 5.7%, mix 29.3%, full 40.0% (unchanged); baseline 47.8% both (q0 20.1%, q8 42.3%). Small: the RF
generator is one of three etch parts, and the baseline orders what it needs either way; the rule moves how much of it is imported.
