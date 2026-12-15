# FE9: fresh-eyes review (domain expert in semiconductor equipment and China's industry, plus methods referee)

Written 2026-10-27, 03:05 to 03:15 EDT. I read only what the brief allows: `docs/ODD.md`, `model/` (mainly `china.py`, `phase2.py`),
`configs/toy.yaml`, `params/*.csv`, `evidence/tables/derivations.csv` and the bill texts in `raw/bills/`. I did not read any results.
A forked helper checked the bill texts and ran web searches (sources below). It wrote no files.

I found the headline from the config: the scenario block is `phase6`, the headline pair is `[M, TC]` with policy `none` (M is S. 4281
with the Netherlands and Japan mirroring it, KR/SG bonders, sunset off; TC is truce collapse), and the reading is at 16 quarters
since the cut. The relative delay is `phase2.lag` on China's frontier-usable installed stock, less the West's.

Labels: **[verified]** means I checked it in the code, the parameter files or a cited source. **[suspected]** means it is my expert
judgement and not checked here.

---

## 1. Top findings, ranked by the damage they would do with experts

### F1. The headline is the case where China does not reprioritise, but AI work is only a tenth of the AI fabs' tools, so that case is a bound, not an estimate
- **Where.** `configs/toy.yaml` phase6 `headline: M` (policy none); `params/china_fleet.csv:4` `fleet.logic.ai_use_share` 0.05|0.10|0.33
  (growth `ai_use_growth_q` 0|0.04|0.10); reallocation is gap-filling up to the AI subfleet's own baseline
  (`model/china.py:1103-1128`, `allocate`); `realloc.mix.reach` 0.3|0.8|1, `realloc.mix.lag_q` 0|0|4.
- **What is wrong.** Under policy none, a cut on the AI fabs' scanners removes AI chips in proportion. That happens even though,
  at the central value, about 90% of the same fabs' tools keep making phone SoCs, CPUs and mature-node parts. **[suspected]** Anyone
  who follows SMIC and Huawei will say the opposite has been the record since 2023: Huawei/HiSilicon has had first call on N+2
  capacity, and Beijing's policy is to put AI first. The `mix` channel can close the AI gap almost at once (reach 0.8, lag 0) while
  the shortfall is under about 9x the AI share. So the realistic delay is set by the reallocation rows (judgements) and by what
  the cut does to the donor lines, not by the rows that drive policy none.
- **Why it matters.** A press headline taken from the "upper reference" will be read as the estimate. Experts will say the bill
  mainly hits China's non-AI output and that AI output is protected.
- **Fix.** Make the headline a reallocation case (`mix`, or a drawn mixture over policies with weights stated as a judgement), with
  `none` as the bound beside it. Report the loss in China's non-AI output (`rest`) next to it, because that is where this model
  says the bill bites. Add evidence for `ai_use_share`: SMIC's advanced-node wafer split by customer, or analysts' HiSilicon wafer
  starts (TechInsights, SemiAnalysis).

### F2. Node progress (compute per chip) does not depend on the tools the bill denies
- **Where.** `configs/toy.yaml:234` `chip_growth_cut: none`. `model/china.py:1263` gives
  `chip_gain = _grown(conv.chip_growth_q)` "for the baseline and every scenario alike", and line 1534 has
  `made = chip_rate * chip_gain[t]`. `params/china_conversion.csv:23` has `conv.chip_growth_q` 0.01|0.10|0.20 a quarter.
  `conv.chip_growth_tool_share` 0|0.5|1 exists, but only the variant `growth_slip` reads it.
- **What is wrong.** **[verified in code]** A cut lowers the number of working tools. Compute per chip still follows the
  no-control roadmap at 10% a quarter (46% a year), including the yield and node-migration terms. The row's own derivation says
  the central is built from "yield terms" (Goldman 0.05 a quarter, Morgan Stanley 0.11) plus Ascend's per-die design rate.
- **Why an expert would object.** **[suspected, standard industry view]** Moving SMIC from N+2 to N+3 or "5 nm" without EUV means
  SAQP and more immersion passes, more etch and deposition steps per wafer, and tighter overlay that depends on OEM calibration.
  Denying scanners, etch tools and service is what slows that migration. It is the bill's stated purpose. Two things follow:
  - The model gives the baseline its node gains for free in tools. Per-tool throughput `kappa0` does not rise with litho passes,
    and the per-tool gain applies only to HBM.
  - A scenario keeps those gains with no imports and no service.
  A roadmap slip is months of delay one for one. This is plausibly the largest omitted channel, and it biases the headline down.
- **Fix.** Make `chip_growth_cut: shortfall` the default, or report it as a co-headline. Split `conv.chip_growth_q` into a design
  term (Ascend per-die, not tool-bound) and a process term (yield and node, tool-bound). Put the process term on
  `chip_growth_tool_share`, and narrow that share from what is known of SMIC N+2/N+3 SAQP step counts (TechInsights teardowns
  give layer counts). Either way, add process intensity (litho passes per wafer rising with node) to the baseline's tool need.

### F3. The months metric is driven by growth-rate judgements, and those judgements are set unevenly on the two sides
- **Where.** `model/phase2.py:107-137` (`lag`: months = t - t', with t' read off each side's own baseline). China:
  `conv.chip_growth_q` 0.01|0.10|0.20 (a 20x range), `conv.growth_late_share` 0|0.33|1 (the full range, a placeholder by its own
  derivation, B9-003), `hbm.growth_q` 0|0.16|0.22. West: `west.gate_growth` -0.02|0.03|0.13, `west.perf_growth_q` 0.02|0.05|0.09.
- **What is wrong.** To first order, delay ≈ -ln(scenario/baseline) / baseline growth. `phase2.lag_approx` uses exactly this as
  its check.
  - China's months are divided by a fast assumed growth: compute per chip at 10% a quarter on top of fleet growth.
  - The West's months are divided by a slow one: the central growth of power additions is 0.03 a quarter, against the filings'
    0.105-0.13 for 2024-26 that the row's own derivation cites (RWP-025).
  - So the same percentage shortfall becomes fewer months for China and more months for the West. Both effects shrink the
    relative delay.
  - Because the growth rows are not touched by the cut (F2), the headline's spread mostly reflects the spread of the growth
    rates, not of the bill's effect.
- **Why an expert (statistician) would object.** The quantity being reported is a ratio. Its denominator is the least-evidenced
  row in the model (graded C/D, with a "full-range placeholder" in its derivation).
- **Fix.**
  1. Report each side's shortfall in percent at 16 quarters next to the months, so it is clear how much of the months comes from
     the growth assumption.
  2. Report the months conditional on terciles of `conv.chip_growth_q` and `west.gate_growth`.
  3. Base both growth paths on the same kind of evidence: Epoch's chip-sales series for both sides, with China's split into
     Huawei dies, packages and HBM.
  4. Narrow `conv.growth_late_share` or state it as a slice.

### F4. Domestic toolmakers' imported subsystems are not cut, although the text reaches them
- **Where.** `configs/toy.yaml:202` `dom_tool_parts: none`; variant `dom_tool_parts` at `configs/toy.yaml:672`; `china.dom_kit`
  (`model/china.py:250`).
- **What is wrong.** **[verified]** At the default, domestic tool deliveries (Naura, AMEC, SMEE, Kingsemi) are untouched by the
  bill. The config's own note says the US part lever reaches the makers under S. 4281 3(g)(9)(B)(iv).
  **[suspected, widely reported]** Chinese etch and deposition tools depend on US and allied subsystems: RF generators and
  matching (MKS, Advanced Energy), mass-flow controllers, vacuum valves (VAT), dry pumps (Edwards, Ebara), ESCs and ceramics
  (Japan), and the Japanese subsystems inside SMEE scanners (the model's `litho.dom_jp_part` acknowledges these).
- **Why it matters.** The domestic response `alpha_tool` (etch 0.1|0.3|1, track 0|0.3|1) is what fills the gap after a cut. If
  the cut also starves that response, the model's offset is too large. This biases the headline down.
- **Fix.** Turn `dom_tool_parts: lever` on with rows `<g>.dom_imp_share`, `dom_imp.stock_q` and `dom_imp.loc_q`. Base the rows on
  Naura's and AMEC's prospectuses and annual reports (their "core components" import-dependence disclosures and inventory
  build-ups of 2023-25) and on MKS and AE 10-K China revenue.

### F5. Substitute memory is assumed able to stand in for all missing HBM, at 60% of a chip's value for inference, with no evidence
- **Where.** `params/china_hbm.csv:164-171`: `mem.alt_share_max` 0.3|**1**|1, `mem.alt_inference_value` 0.3|0.6|0.85,
  `mem.alt_training_value` 0.05|0.3|0.5. `hbm.headroom` 0.15|0.6|1.6 (`params/china_hbm.csv:2`). Used in
  `china._chain_output` (`model/china.py:791-801`).
- **What is wrong.**
  - **[verified]** The derivation of `mem.alt_share_max` cites no evidence for the value. It is "kept" because its value of
    information on the canonical run is 0, which is circular: VOI is computed under these same ranges.
  - **[suspected, from public specs]** An accelerator fitted with LPDDR5X or GDDR instead of HBM has roughly 1/5 to 1/8 of the
    bandwidth (about 0.5 TB/s against 3+ TB/s). Decode-bound inference throughput scales close to bandwidth, so 0.6 for inference
    is high; 0.15-0.35 is more defensible. Huawei's own response (the "HiBL" low-cost HBM on Ascend 950PR) is a cheaper HBM, not
    LPDDR.
  - Epoch's Huawei roadmap (2026) says HBM is the binding constraint on Ascend output. If so, the bill's HBM-tool cut (TSV
    etch, KR/SG/JP bonders) works through this tier. A generous substitute makes the HBM cut nearly free for China.
- **Fix.** Set `mem.alt_inference_value` to 0.15|0.3|0.5 and `mem.alt_share_max` to 0.2|0.5|1 (the central off the end), as
  judgement with the bandwidth arithmetic written down. Test whether HBM binds against Epoch's and SemiAnalysis's Ascend packaging
  versus HBM-stack counts, not against VOI.

### F6. What the headline counts: compute rented offshore is counted in full and cannot be cut; domestic chips count at half
- **Where.**
  - `nonfab.rented.fu_share` = 1 (fixed, "definitional").
  - `conv.fu.share_new.T2k` 0.35|0.5|0.7 (grade D, judgement; its own note says it "sets how fast a cut shows in the headline").
  - `nonfab.rented.share` 0.17|0.55|1.1 times fab output, growth 0.03 a quarter near term and 0 later.
  - `conv.fu.N_Z0_quarters.T2k` 5|10|20 (grade D).
  - The S. 4281 scenarios carry no CHIPS lever, so no non-fab stream is cut.
- **What is wrong.** **[verified, arithmetic on the centrals]** At t=0 the additions to the frontier-usable stock are:
  domestic 0.5 x 1.0, rented 0.55 x 1.0, smuggled 0.3 x 0.4, licensed (ration) 0.03 x 0.8, and stockpile about 0 after
  mid-2026. So domestic output is only about 40% of what enters the counted stock, and the bill reaches only that part. On top of
  that sits a starting stock of 10 quarters of output.
  - Counting ByteDance and Alibaba capacity in Johor at 100% as China's frontier compute, while counting Huawei's own SuperPoD
    output at 50%, is the kind of asymmetry a critic picks up immediately.
  - It also cuts the other way. IFP (2026) projects remote access to Chinese entities rising from about 1M to 2.8M H100e by
    end-2027, far faster than 0.03 a quarter. So the share and growth rows look low as well as being uncuttable.
- **Fix.**
  1. Report the in-China stock (`stock_in_china`) as a co-headline, since the bill is about China's own tooling.
  2. Derive `conv.fu.share_new` from Huawei's cluster deliveries: CloudMatrix 384 and Atlas SuperPoD counts, against 910C/950
     unit output.
  3. Re-derive `nonfab.rented.share` and its growth from IFP, SemiAnalysis and the Malaysian data-centre pipeline, and state the
     remote-access rule's probability as a slice.

### F7. "Already cut" US servicing: a wide range and a judged concentration decide how much new cut the AI fabs get
- **Where.**
  - `params/china_litho.csv:91` `logic.pre_cut.US` 0.1|0.6|1.
  - `params/china_fleet.csv:9` `fleet.pre_cut_conc` 0|0.7|1 (judgement, "the record has no count").
  - `hbm.pre_cut.US` 0|0.7|1.
  - `configs/toy.yaml:197` `china_pre_cut: service`. Tools already without service "lose nothing more".
- **What is wrong.** **[suspected, legal]** The 2022 rule (EAR 744.6) restricts *US persons*. Foreign subsidiaries of US
  toolmakers are not US persons, so Lam, AMAT or KLA China staff who are Chinese nationals were not necessarily covered.
  Reporting from 2023-25 suggests support at many Chinese fabs continued through local staff. The row's source is a TrendForce
  relay of a Bloomberg story (B5-016), not a count.
  - With 0.6 x a 0.7 concentration, most US-vendor etch tools at the AI fabs are treated as already degraded in the baseline.
    That shrinks the bill's new bite there and adds to the rest-of-fleet loss instead.
  - If the true share is low, the delay is larger; if high, smaller. Either way, a 0.1-1 range on a parameter that a filing
    could pin is not defensible.
- **Fix.** Lam's, AMAT's and KLA's 10-K and earnings-call figures on China customer-support and services revenue for 2022-26 give
  a direct test. If services revenue in China kept growing, the share already cut at advanced fabs is low. Also read BIS's 744.6
  FAQs and the October 2023 and December 2024 clarifications on servicing by foreign subsidiaries.

### F8. Servicing is cut across the whole fleet, but the text reaches covered facilities only
- **Where.** `configs/toy.yaml:190` `service_scope: fleet`; scenario M `"service:US": 1.0` and allied servicing "in full from the
  lever's start" (`ally_leak_scope: part`).
- **What is wrong.** **[verified in `raw/bills/S4281-is.htm`]** The allied requirement is "the servicing of all applicable items
  at any covered facility" (3(b)(1)(B); 3(c)(3)(B) "in any covered facility located in a country of concern"). The countrywide
  clause (3(c)(1)(A)) covers equipment "produced in the United States", not servicing. SA 6691 is also facility-only. The ODD
  admits the fleet-wide reach for US-firm tool imports. The same point applies with more force to servicing.
  - The fleet-wide fade degrades the donor pool. That matters for every reallocation case (F1), which may become the realistic
    headline.
  - The part pools are fleet-wide too (`china.py:1466` comment: "wear and the part pools stay the whole fleet's"). So fleet-wide
    loss of repair (`repair_mode: cut_dependent`) drains the shared pools the AI subfleet draws from.
- **Fix.** Make `service_scope: facility_named` (or `facility`, with `covered_share` from the covered-facility list: SMIC
  advanced, Huawei-linked, CXMT, YMTC) the default for allied servicing. Keep `fleet` as the variant for a BIS-maximal
  implementation.

### F9. China does not buy ahead between passage and the cut (`surge: false`)
- **Where.** `configs/toy.yaml:348` `surge: false`. The only buying ahead left is the 1.3-quarter allied grandfather window
  (`ally.leakage.window_q` 1|1.3|4).
- **What is wrong.** **[verified, web]** China's share of ASML system sales reached 41% in 2024 (33% in 2025). CTS estimates
  about 90 NXT:1980i imports a year in 2024 and 2025, against a pace about half that before the 2023 rules. Buying ahead of
  controls is the best-documented Chinese response. The bill also gives 150 days plus a waiver of up to 90 days before
  certification, and a passage-to-enactment window on top.
- **Why it matters.** Each quarter of imports at a surge pace is about 4-8% of the immersion fleet. That is the same order as the
  cut's own effect on fleet growth over the first year.
- **Fix.** Turn `surge` on by default. Set `surge.delivery_cap` from ASML's output (about 130 ArFi a year worldwide) and its China
  backlog: ASML's 2023-24 reports gave the China backlog share. Count parts stockpiling separately. The record (RSC-021) shows
  none, which deserves a second look at 8486.90 imports from Japan and the Netherlands in 2024-26.

### F10. The West's retaliation delay rests on near-full-range judgements and subtracts directly from the headline
- **Where.** `west.nd_magnet.exposure` 0.05|0.41|0.95 (judgement; "no evidence row measures it"); `retal.TC.depth.ree`
  0.25|0.75|1, `.metals` 0.15|0.75|1; `west.nd_magnet.soften_full_q` 16|28|60; `west.nd_magnet.stock_months` 1|2.5|12.
- **What is wrong.** The relative delay is China's months less the West's. Any months of West delay from a magnet or metals
  cutoff come straight off the headline. **[verified]** The exposure row is a judgement spanning 19x.
  - The validation pattern for this channel (April 2025 magnet licensing, no visible disruption) tests only a mild shock, so it
    cannot calibrate the TC case.
  - **[suspected]** Data-centre experts will say the build-out binds on transformers, switchgear, turbines and grid
    interconnection, not on NdFeB in EC fans. EC fans in CRAH and fan walls mostly use ferrite (the derivation's own P4A-052).
    Permanent-magnet chillers are a minority of installed tonnage.
- **Fix.** Pin exposure from Vertiv's, Schneider's and Trane's product mix: the share of magnetic-bearing chillers in
  data-centre chiller shipments, and EC-fan magnet type. Use the US Census and USITC 8505.11 import series to read 2025's licensing
  effect on magnet imports month by month. Report the China-only delay beside the relative delay so readers can see what the West
  term contributes.

### Methods notes (lower damage, but referees will raise them)
- **Judged ranges.** 709 of 1,133 rows are graded "none". Every judged row is drawn PERT with its mode at the judged central, or
  uniform when the central is the midpoint. So the headline's interval mostly reflects how widely judgements were written, not
  uncertainty in any external sense. Two specific problems:
  - A central at a range end (`mem.alt_share_max` 1 of 0.3-1; `ally.leakage.NL` 1 of 0.6-1) concentrates mass at the end.
  - The interval changes when the PERT/uniform family changes (`draws_*` variants run on their own).
  Fix: publish the headline with the five most influential judged rows held at the low, central and high value (as slices),
  and state that the interval is conditional on the stated ranges.
- **VOI is used to decide not to research rows** (`hbm.headroom`, `mem.*`). VOI computed under the very ranges in question
  cannot show that a row is unimportant if the range is wrong. That is circular.
- **Sunset.** **[verified]** S. 4281 has no sunset; H.R. 8170 3(h) has a five-year one. Scenario M correctly sets
  `sunset: false`. The global default `model.sunset: true` should be renamed or documented so no S. 4281 run inherits it.

---

## 2. Parameters

| param_id | Current (low/central/high) | Problem | Proposed | Source / evidence to use | Confidence |
|---|---|---|---|---|---|
| conv.chip_growth_q | 0.01/0.10/0.20 per q | (b) too broad; mixes tool-bound and design terms (F2, F3) | split: design 0.00/0.05/0.09 (untouched by the cut), process 0.02/0.05/0.08 on `chip_growth_tool_share` | Ascend die/package roadmap (Epoch Huawei roadmap 2026); TechInsights N+2/N+3 | medium |
| conv.growth_late_share | 0/0.33/1 | (b) full-range placeholder (own derivation) | report as slices {0.33, 0.66, 1} | B9-003; Epoch long-run growth | medium |
| conv.chip_growth_tool_share | 0/0.5/1 (unused by default) | read only by a variant | 0.3/0.5/0.8, used by default | SAQP layer counts; SMIC N+3 timing | medium |
| west.gate_growth | -0.02/0.03/0.13 | (a) central below every filing cited in its own derivation (0.105-0.13 for 2024-26) | 0.00/0.06/0.13 with the ceiling kept | hyperscaler 2027 capex guidance (Jan-Feb 2027) | medium |
| mem.alt_inference_value | 0.3/0.6/0.85 | (a) no evidence; bandwidth arithmetic says lower | 0.15/0.3/0.5 | LPDDR5X vs HBM3 bandwidth; Ascend 950PR specs | medium |
| mem.alt_share_max | 0.3/1/1 | (a) central at the end, no evidence | 0.2/0.5/1 | Huawei/Cambricon product specs; CXMT LPDDR output | low-medium |
| hbm.headroom | 0.15/0.6/1.6 | (b) 10x; kept on VOI = 0 (circular) | narrow from HBM stacks vs logic dies | SemiAnalysis/Epoch Ascend packaging vs HBM stacks; Korean customs 8542.32 to China 2024 | medium |
| conv.fu.share_new.T2k vs nonfab.rented.fu_share | 0.35/0.5/0.7 vs 1 | (a) asymmetric weighting, grade D | derive both from cluster deliveries; or report the in-China stock as co-headline | Huawei CloudMatrix/SuperPoD counts; IFP remote-access estimates | medium |
| nonfab.rented.growth_q_near / _late | -0.05/0.03/0.10; -0.10/0/0.08 | (c) too low/narrow vs IFP's ~1M to 2.8M H100e by end-2027 | near 0.05/0.12/0.20 | IFP 2026; Malaysian DC pipeline (Johor) | low-medium |
| logic.pre_cut.US | 0.1/0.6/1 | (b) range a filing could pin; legal basis unclear (US persons rule) | derive from US OEM China services revenue | Lam CSBG, AMAT AGS, KLA service revenue by region, 10-K/10-Q 2022-26 | medium |
| fleet.pre_cut_conc | 0/0.7/1 | (a) judgement with no record, and it decides the new bite at AI fabs | 0.2/0.5/0.8 until evidence | same filings; BIS Entity List timing | low |
| fleet.logic.ai_use_share | 0.05/0.10/0.33 | (b) decides whether reallocation can close the gap (F1) | keep the range but make it a reported slice | SMIC wafer split by customer; HiSilicon wafer starts (analysts) | medium |
| west.nd_magnet.exposure | 0.05/0.41/0.95 | (b) 19x, no evidence row | 0.05/0.2/0.5 | chiller/fan magnet type (Vertiv, Trane, ebm-papst); USITC 8505.11 | low-medium |
| litho.M0 | 8/16/30 per q | (c) slightly low central vs CTS 2024-25 (~22/q) but 2026 guidance lower (ASML China ~20% of sales) | keep the range; add pullforward/surge | ASML 2026 quarterly China share; Dutch export statistics 8486.20 | medium |
| litho.N_W0 | 330/390/420 | fine; high end needs ~25/q in 2026, above ASML's 2026 China guidance | 330/385/410 | CTS (343 at 2026Q1); ASML 2026 | medium-high |
| litho.alpha_tool | 0/0.05/0.30 | consistent: no volume SMEE immersion tool confirmed 2025-26 | keep | web check (SMEE status) | medium-high |
| scenario.cut_effectiveness.part | 0.1/0.5/1 | (b) partner-mirror data could narrow it | narrow from the mirror gap | 8486.90 exports JP/NL/US/KR/SG/MY to CN vs Chinese imports, 2023-26 | medium |

---

## 3. Mechanisms

1. **Node migration without extra tools** (F2). The baseline's per-chip growth needs no extra litho or etch passes. Per-tool
   throughput (`kappa0`) is constant on the logic chain (`china._groups`; `per_tool_gain` applies only to chains with `growth`).
   The cut never touches the roadmap (`chip_growth_cut: none`). The effect is missing in both the baseline and the scenario, and
   leaving it out biases the delay down.
2. **Gain from yield and node growth multiplies HBM-bound output** (`chip_growth_hbm: all`, `china.py:1534-1545`). When the HBM
   chain binds, yield and node gains on logic do not create HBM stacks, yet `made = chip_rate * chip_gain` applies them anyway.
   The variant `logic` is the right default. **[verified in code]** This is a double count of growth wherever HBM binds, and the
   fixed `hbm.growth_q` path already carries HBM's own growth.
3. **Domestic substitution is not cut** (F4): `dom_tool_parts: none`.
4. **Servicing reach** (F8): fleet-wide against facility-only text; shared part pools carry the fleet-wide repair loss.
5. **No buying ahead before the cut** (F9): `surge: false`, `pullforward: false`.
6. **No tool retirements** (`fleet_growth` docstring: "The model retires no tools"). Over nine years, a fleet with 2019-2025
   vintages will retire few immersion tools, so this is acceptable. Etch chambers and RF parts age faster, and that is carried by
   parts only.
7. **Relative-delay construction** (F3). Subtracting months that rest on different growth denominators. Report the shortfalls
   too.
8. **The rest of the fleet as donor.** Reallocation is capped at the AI subfleet's baseline (`allocate`). That is correct as a
   ceiling, but under `none` nothing moves at all, which is implausible for China (F1).

---

## 4. What I would check first with a large corpus of filings, earnings calls and customs data

1. **US OEM China service revenue, 2022-26** (Lam CSBG, AMAT AGS, KLA services, by region): sets `logic.pre_cut.US` and
   `pre_cut_conc` (F7).
2. **Naura, AMEC, SMEE and Piotech prospectuses and annual reports**: share of imported core components, inventories of them, and
   localisation plans. Sets the `dom_tool_parts` rows (F4).
3. **Partner-mirror customs for 8486.20/8486.90** (NL, JP, US, KR, SG, MY to CN) against Chinese imports, monthly 2022-26:
   buying ahead before each rule (F9), parts leakage (`cut_effectiveness.part`), and the 2026 import pace (`litho.M0`).
4. **SMIC earnings calls and annual reports**: advanced-node capacity statements, capex mix, utilisation, and any wafer split by
   application. Sets `ai_use_share` and how far reallocation can go (F1).
5. **Huawei and CXMT**: Ascend unit output against HBM-stack supply (Korean 8542.32 exports to China 2024; CXMT prospectus).
   Sets `hbm.headroom` and the memory-tier rows (F5).
6. **Epoch's chip-sales series** for both sides' growth: set `conv.chip_growth_q` and `west.gate_growth` on the same basis (F3).
7. **Chiller and fan makers' product mix and USITC 8505.11 monthly imports in 2025**: sets the West magnet exposure (F10).

## Sources checked (web, via the helper; search summaries unless stated)
- ASML China share of system sales: 41% (2024), 33% (2025), about 20% guided for 2026: SCMP; Caixin 2026-01-29; heise.de/-10773273.
- CTS (Oct 2026): 343 immersion tools at Chinese-owned fabs from 2012 to early 2026, about 90 NXT:1980i imports a year in 2024
  and 2025: trendforce.com/news/?p=64844.
- SMEE: no confirmed volume shipment of its 28 nm immersion tool in 2025-26.
- Domestic equipment share in China: CSIA 35% (2025), with etch and deposition above 40%; Yole 23%.
- Nvidia H200: licensed from December 2025 and January 2026, but shipments "extremely rare" by July 2026 (Bloomberg Law, bgov).
- Epoch chip smuggling (April 2026): about 660k H100e cumulative through 2025 (median).
- Epoch Huawei roadmap (2026): HBM binds Ascend output.
- IFP: remote access for Chinese entities rising from about 1M to 2.8M H100e by end-2027.
- Bill texts: `raw/bills/S4281-is.htm` (no sunset; servicing at covered facilities); `raw/bills/HR8170-ih.htm` 3(h) (five-year
  sunset); `raw/bills/SA6691-CREC-2026-07-14-pt1-PgS3947.htm` (servicing at covered facilities, no sunset).
