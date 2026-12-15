# Yttrium: what a Chinese cut would do to the US AI build-out

**The estimates here are separate estimates, NOT MATCH model outputs.** Only the West-delay numbers quoted from
`../us_cost/US_COST.md` are model output. No model was run. Every number is a row of `yttrium.csv` (F = sourced fact,
E = input to the estimate, O = output of the estimate), with a source and a grade.

Grades follow the repo:
- **A**: official data, a filing, or the actor's own words, opened.
- **B**: reputable press quoting the company or an official, or two outlets that agree.
- **C**: one secondary source, or my arithmetic on A/B data.
- **D**: judgement, recall, or not checked.

The arithmetic is in `yttrium_estimate.py` (20,000 draws, seed 20261112; it runs in about a second). Its output is in
`yttrium_estimate_output.txt`. Research date: 2026-11-12. Channel analyst: yttrium.

## The short version

1. **China is effectively the only source, and the cut is already in force.**
   - The US imports all its yttrium (F01, A). China supplies 70% directly (F02, A). The rest comes through Germany,
     Austria and Korea, and USGS says nearly all of it was processed in China, so the embedded Chinese share is close to 1.
   - Yttrium has been under licence since April 2025 (Ann. 2025 No. 18). It was never part of the truce suspension
     (F25, A). Today's flow is already a licence squeeze.
   - China's world exports of yttrium oxide are down 30% in 2025 and about 55% in 2026 against 2024 (F04, A). In May and
     June 2025 China recorded no exports at all (F05, A).
   - The cut to Japan is near-total: 1,572 t in 2024, 18 t in Jan-Sep 2026 (F07, A). Japan says it is "months, not years"
     from running out (F17, C).
   - US direct supply is not cut to zero. China shipped 136 t to the US in Jan-Sep 2026, against 329 t in 2024 (-45%
     annualised, F06, A). Korea and Austria get more than before (F08, A).
   - The price outside China is 69x to 196x what it was, about USD 1,150-1,500/kg against USD 8-9 inside China
     (F12 B, F13 C, F14 C).
2. **The use that touches the AI build-out, turbine coatings, needs very little.**
   - Data-centre gas turbines need about **1 t of yttria a year** [0.4-2.2] (O09, D, my arithmetic). That is about
     0.1% of China's 2026 exports and 0.01% of world output.
   - At today's ex-China premium that costs US AI buyers about **USD 1m a year** (O10, D). Price is not the problem.
     The question is only whether any oxide can be had at all.
3. **The record so far:** 19 months of the control, two months of zero exports, and eight months of near-zero US supply.
   Coating makers paused production and rationed, and protected their big engine customers (F12, B). No gas-turbine
   maker has reported output limited by yttrium (F16, B). GE Vernova is building stocks with the US government (F15, B).
4. **Rough delay to the US AI build-out from yttrium alone.** These are separate estimates, not model outputs, given as
   median [5-95%] months at year 2:

   | Case | Washington holds | Resolved by a deal (2025-style) |
   |---|---|---|
   | Truce collapse (licence squeeze deepens) | 0.06 [0-0.25] | 0 [0-0] |
   | Broad cutoff (R4: China targets the coating chains of turbines for US AI) | **0.26 [0-1.0]** | 0 [0-0] |

   - Year 4 is about the same: TC 0.06 [0-0.29], R4 0.29 [0-1.2] (O01, O03).
   - A deal case is zero because stocks outlast a cut of 1-9 months in 97% of draws.
   - The worst corner is about 20 months: no outbidding, no rerouting, 3 months of stock, 3 years to new supply, and all
     on-site gas waiting on coated turbines (O05, D). The 2025-26 record contradicts that corner.
5. **Dollars.** These are separate estimates, not model outputs:
   - The price premium is about **USD 1m a year** (O10).
   - As a scale only, the R4-hold delay defers about **USD 16bn** [0-62] of big-four capex by year 2, and the TC-hold
     delay about USD 3bn (O08). That is spending moved later, not lost.
6. **Outbidding mostly works here.** AI buyers can pay their way through, because their need is about a thousandth of
   the turbine-coating market. It fails only if China enforces end-use bans against re-exporters as well (section 2.3).
7. **Against the model.** The model counts nothing for yttrium: the `west_gas_inputs` flag is off and no retaliation set
   names yttrium.
   - Under TC this estimate does not change the model's median of 0.
   - Under R4 with Washington holding, it adds roughly **a quarter to a third** of the model's whole R4 West delay
     (0.26 against 0.9 months at year 2).
   - The fab channel (etch-chamber coatings) is not counted either: the model has no `yttria_fab` input. The chip gate
     is exogenous, but chips are built from inputs the model cuts (tungsten, HF), so a coating shortfall would show up
     once `yttria_fab` is an input (section 2.5; `fab.md`; `MODEL_PLAN.md` section 3).

## 1. The facts

### China's share, direct and embedded

| What | Value | Grade | Row |
|---|---|---|---|
| US net import reliance | 100%; no commercial US separation or refining | A | F01 |
| China's share of US import sources (2021-24) | 70% (Germany 11, Austria 8, Korea 4); "nearly all" derived from China-processed concentrate | A | F02 |
| World mine output (2025) | 10,000-15,000 t Y2O3, China most of it, Burma a significant share (processed in China) | A | F03 |
| Heavy rare-earth processing in China | 99% (CSIS, 2023, via Oregon Group) | C | F17 |

The embedded route matters. Yttria reaches turbines as yttria-stabilised zirconia (YSZ) powder, made by powder and
coating firms in Japan, Europe and the US and sprayed by OEMs and coaters. Yttrium shipped from Germany and Austria is
Chinese-derived (F02, F17), so allied suppliers do not dilute the dependence. They pass it on. Japan's powder makers are
already cut off: Tosoh suspended a zirconia powder customer in June 2026 (F17, C).

### Flows and the control so far (China customs, HS 28469011, tonnes; A unless marked)

| To | 2024 | 2025 | Jan-Sep 2026 | Row |
|---|---|---|---|---|
| World | 2,747 | 1,927 (-30%) | 934 (annualised 1,245, -55%) | F04 |
| Japan | 1,572 | 1,240 | 18 (-98.5%) | F07 |
| US | 329 | 84 (60 of it in January, before the control) | 136 (annualised -45%) | F06 |
| Korea | 256 | 235 | 318 | F08 |
| Austria | 0 | 60 | 220 | F08 |
| Germany | 79 | 138 | 106 | F08 |

- **May-June 2025:** no exports recorded to anyone (F05).
- **Reuters:** 17 t reached the US in the eight months after April 2025, against 333 t in the eight months before
  (F12, B).
- **Licences are discriminating by buyer.** Japan is cut (Ann. 2026 No. 1, with Mitsubishi Heavy Industries Aero Engines
  entity-listed in February 2026, F17). Korea and Austria get more than before.
- **Correction for the repo (design note only):** the `west.yttrium.pre_cut` note says US imports are down about 95% in
  2026. That fits April-December 2025. China's customs data show 2026 at about -45% on 2024 (F26, A).

### Prices (episodes)

| When | Ex-China | China | Grade | Row |
|---|---|---|---|---|
| Jan 2025 | about USD 6/kg (Europe) | about 7 | B | F10 |
| Nov 2025 | USD 270/kg Europe (Argus), +4,400% | about 7 | B | F10 |
| Feb 2026 | 69x a year earlier; coaters pause and ration | | B | F12 |
| May 2026 | nearly USD 1,100/kg | | C | F13 |
| Sep 2026 | CIF North America 196x DDP China (about USD 1,500/kg) | | C | F14 |
| Oct 2026 | USD 1,150/kg (Argus via FT) | USD 9/kg | C | F13 |
| China export unit value | | 7.6 (2024), 8.6 (2025), 20 (2026), 29 (Sep 2026) | A | F09 |

The ex-China figures are assessments, not volume-weighted trades. Licensed volumes still leave China at USD 20-30/kg
(F09). The spike is the price of unlicensed, scarce material.

### Uses that touch the AI build-out

- **Gas turbines.** YSZ thermal-barrier coatings sit on combustors, transition pieces, blades and vanes. They are reapplied
  at hot-gas-path overhauls (about every 24,000 hours, D). Without them the hot section cannot run at rated firing
  temperature (F12: "Without regular application of these coatings, engines cannot be used").
  - Turbine demand is huge, and the turbine slots are the bottleneck. GE Vernova has 122 GW of backlog plus slot
    reservations (F23, A/C). Siemens Energy has 69 GW and MHI 35 GW. Data centres are about 20% of GE Vernova's gas mix.
  - The repo puts on-site or dedicated gas at 20-60% of new US AI power (E01, C). Of that gas power, 30-100% is coated
    turbines rather than engines or fuel cells (E02, C placeholder).
- **How much yttria the turbines need.** About 1,000-1,500 t of YSZ powder a year was sprayed on turbine parts (2011,
  F21, C). That is about 100 t of Y2O3. S&P puts aerospace and power TBC at about 1,000 t in 2025 (F22, C). The
  data-centre slice is 0.4-2.2 t of Y2O3 a year (O09, D: 20-250 kg per GW times 5-15 GW a year).
- **Etch chambers in fabs.** Yttria and yttrium-fluoride coatings and liners resist fluorine plasma. They wear and are
  refurbished on a cycle. Industry sources told Reuters that shortages would lengthen production times and raise costs,
  but that shutdowns were unlikely (F24, B). AGC has seen no disruption (C). Chip output had not been hit by Feb 2026
  (F12, B).

### Stocks along the chain

- **Outside China:** 1-12 months of consumption, varying widely by firm (F11, B, Nov 2025).
- **GE Vernova:** inventory for the rest of 2025 "and into next year". It is building stocks with the US government and
  buys "opportunistically" (F15, B).
- **No US government stockpile figure** (F01, A). Project Vault names GE Vernova as a user, but its composition is
  unpublished (US_EXPOSURE.md F48).
- **Japan:** about 10-11 months into a near-total cut, it is "months" from running out (F17, C). That is the best
  natural measure of a chain's stock: roughly a year for a large user with a 15-year stockpiling habit.

### Non-Chinese capacity and when it can grow

| Source | What and when | Grade | Row |
|---|---|---|---|
| Lynas, Malaysia | 5,000 t/yr heavy-rare-earth plant; yttrium and samarium about 44% of output; first yttrium **early 2028**; 75% of its heavy oxides promised to Japan to 2038 | C | F18 |
| ReElement, Indiana | Yttrium among its products; initial production targeted Q3 2026; said 200-400 t/yr of oxide by early 2026; no deliveries found; USD 80m loan withdrawn | C | F19 |
| USA Rare Earth (LCM, UK) | Yttrium metal from oxide (April 2026), not new oxide | C | F19 |
| Benchmark, Sep 2026 | "ongoing US production" capped North American prices | C | F14 |
| Energy Fuels | No yttrium circuit | D | F19 |

The turbine slice is so small that the first non-Chinese tonnes would cover it. What sets the timing is first usable
oxide plus 6-12 months to qualify new powder in coatings (E05, D). Read together, this gives 2028, as the repo's
`west.yttrium.sub_start_yr` already says.

### Substitutes

- Zirconia can be stabilised with CaO or MgO, but with lower toughness (F20, A).
- The main alternative TBC chemistries use gadolinium (controlled), scandium (controlled) or ytterbium (in the suspended
  October 2025 package) (F20, D).
- GE Vernova is "investing in alternatives" with cost or performance trade-offs (F15, B).
- Design-out of a hot-section coating takes years of qualification, not months.

## 2. The estimate

### 2.1 Method

This is a separate estimate, not a model output (`yttrium_estimate.py`):

> delay(H) = E × k × W(H) × (1 − takeover)

- **E**: the share of new US AI power that waits on new coated turbines, `west.src.gas.share` × `west.src.gas.input_dep`.
  Central 0.23 [0.13-0.38] (O06).
- **k**: the share of the US-AI turbine coating supply actually lost while the chain is short.
  - TC: k = extra depth (0.2-0.6, E07) × (1 − buy-back 0.7-1.0, E08). Central 0.05.
  - R4: k = depth (0.7-1, E09) × (1 − reroute 0-0.8, E10) × (1 − buy-back 0.2-0.95, E11). Central 0.22 (O07).
- **W(H)**: the months the chain is short within the first H months, max(0, min(relief, H) − stock).
  - Stock is 3/9/24 months (E04).
  - With Washington holding, relief comes at 9/18/36 months (E05).
  - In a deal, relief comes at the shorter of that and the cut's length, 1/3/9 months (E06).
- **takeover**: the share of a turbine shortfall absorbed by other power sources, or by chips binding first: 0/0.2/0.5
  (E03).
- A delayed turbine slot pushes the queue back, so there is no catch-up after relief (as in `optics_estimate.py`).

Central arithmetic for R4 with Washington holding, year 2: 0.23 × 0.22 × (18 − 9 months) × 0.8 ≈ 0.36 months. The
median of the draws is 0.26.

### 2.2 Results (months of US AI build-out delay, median [5-95%]; separate estimates, not model outputs)

| Case | Branch | Year 2 | Year 4 | P(>1 month), year 2 |
|---|---|---|---|---|
| TC | Washington holds | 0.06 [0-0.25] | 0.06 [0-0.29] | 0% |
| TC | Deal | 0 [0-0] | 0 [0-0] | 0% |
| R4 | Washington holds | **0.26 [0-1.03]** | 0.29 [0-1.21] | 5% (9% by year 4) |
| R4 | Deal | 0 [0-0] | 0 [0-0] | 0% |

**"Washington holds" against "resolved by a deal".**
- For yttrium the 2025-style deal did not restore US flow. US arrivals stayed near zero for eight months after the
  November 2025 framework (F06, F12).
- So the deal branch here means a return to today's squeezed flow, not to 2024.
- It costs nothing because stocks outlast a short extra cut.
- The hold branch is what matters. Its size is set by the gap between chain stocks (about 9 months) and first usable
  non-Chinese oxide (about 18 months from a 2027 cut).

**Dollars (separate estimates, not model outputs).**
- Premium on the yttria that US AI turbines need: about USD 1m a year [0.4-2.4] (O10).
- Scale of the delay: the year-2 hold delay defers about USD 3bn (TC) or USD 16bn [0-62] (R4) of big-four capex (O08).
  This is spending moved later, not lost. Turbine-maker margin and other users' losses are not counted.

### 2.3 Data-centre outbidding: can AI buyers pay their way through?

Mostly yes, for three reasons.
1. **The need is tiny.** About 1 t a year (O09) against about 1,000 t of turbine-coating demand and 1,245 t of
   Chinese exports. The repo's `west.yttrium.dc_share` (0.005/0.03/0.15) is far too high for this channel. On O09 it
   is nearer 0.0001-0.001 of the yttrium market.
2. **Value is no object.** At USD 1,500/kg the yttria in a 400 MW turbine costs tens of thousands of dollars, against
   a plant worth hundreds of millions.
3. **The chain already rations in favour of big engine customers** (F12, B). AI buyers already pay for turbine slots.

What outbidding cannot do:
- It cannot create oxide when every holder of Chinese-derived material faces re-exporter liability. Ann. 2026 No. 1
  carries it for Japan's case, and an R4 aimed at US AI would likely copy it. That is why the R4 buy-back is set lower
  (0.2-0.95, E11) than the TC one (0.7-1.0, E08).
- Money can move the oxide that exists outside China. It cannot speed Lynas's 2028 start. Japan has first call on 75%
  of Lynas's output (F18).
- The binding risk is not price. It is a coater or powder maker with no legal supply at all, which is Japan's position
  today.

### 2.4 Checks against the record

- **Two months of zero exports (May-June 2025)** and eight months of near-zero US supply produced no turbine output loss
  (F05, F12, F16). This rules out short stocks combined with no buy-back. The 20-month worst corner (O05) is not
  credible.
- **The Japan cut (December 2025 onward, about -98%)** is the live test of a near-total, targeted cut.
  - Japan is "months" from running out about 11 months in (F17). That is consistent with stocks of 9-12 months for a
    determined importer.
  - If MHI's turbine output is hit in 2027, it is the first real evidence for the R4 hold branch. Watch MHI's quarterly
    statements and Japan's e-Stat yttrium line.

### 2.5 The fab channel (etch-chamber coatings); not in the estimate above

- The model has no input for it today. The chip gate is exogenous, but in the default run chips are built from inputs
  the model cuts (tungsten, HF), so a coating shortfall would show up as West delay once `yttria_fab` is an input
  (`MODEL_PLAN.md` section 3).
- Fabs pay any price, and per wafer the yttria cost is negligible.
- The risk sits with Japanese chamber-part coaters cut off by the Japan-targeted controls. Korea and Taiwan still
  receive Chinese oxide (F08), and Korean, Taiwanese and US coaters can take over some refurbishment.
- **Rough judgement (D, a separate estimate, not a model output):** about 0 at the median under TC and R4. There is a
  tail of a few weeks of lost etch-tool uptime, if Japanese coaters run dry before others qualify. That would fall on
  world chip supply, and through it on US AI chips. The fab analyst's estimate is larger (`fab.md`: yttria 0.06 months
  under TC and 0.27 under R4 at year 2, draw medians, separate estimates, not model outputs). Both are judgements (D);
  `MODEL_PLAN.md` builds its `yttria_fab` rows from the fab analyst's inputs.

## 3. How big this is next to what the model already counts

| | Model (median, months) | This estimate (yttrium alone, separate estimate) |
|---|---|---|
| TC, year 2 | 0 (95th 1.0) | 0.06 hold, 0 deal |
| R4, year 2 | 0.9 (95th 4.0) | 0.26 hold [0-1.0], 0 deal |
| R4, year 4 | 1.4 (95th 6.2) | 0.29 hold [0-1.2] |

- **Under TC, yttrium does not move the model's answer.** That is because the TC is mostly already here: yttrium has been
  under licence since April 2025, outside the truce, and turbines have kept shipping.
- **Under R4 with Washington holding, yttrium is a real but second-order addition:** roughly a quarter to a third of the
  model's whole R4 West delay at the median. It is smaller than the optics channel's 1.8 months
  (`optics.md`).
- **If the model's trial flag were switched on** (design only; no params edited), the rows that would matter, from this
  work:
  - `west.yttrium.dc_share` should be about 0.0001-0.001, not 0.03 (O09). This makes the model's outbidding strong.
  - `west.yttrium.outbid` central should be about 0.9 for a non-targeted cut (E08).
  - The `west.yttrium.pre_cut` note should say -45% in 2026, not -95% (F26).
  - `west.yttrium.stock_months` 3/9/24 and `sub_start_yr` 2028 are consistent with the record (F11, F17, F18).
  - Yttrium would also need adding to the TC and R4 retaliation sets.

## Sources opened

- USGS, Mineral Commodity Summaries 2026, Yttrium: https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-yttrium.pdf
- Reuters, 18 Nov 2025, "A new rare earth crisis is brewing as yttrium shortages spread" (via AJOT):
  https://www.ajot.com/news/a-new-rare-earth-crisis-is-brewing-as-yttrium-shortages-spread
- Reuters, 26 Feb 2026, "Rare earth shortages worsen in US aerospace, chips despite trade truce" (via Kitco; bdnews24):
  https://www.kitco.com/news/off-the-wire/2026-02-26/rare-earth-shortages-worsen-us-aerospace-chips-despite-trade-truce
- Reuters, 10 Dec 2025, GE Vernova and US government yttrium stocks (via Air Freight News):
  https://airfreight.news/articles/full/ge-vernova-working-with-us-government-to-boost-stocks-of-rare-earth-yttrium
- Benchmark Minerals, Q3 2026 rare earths price review:
  https://source.benchmarkminerals.com/article/ex-china-heavy-rare-earths-continue-to-surge-q3-2026-rare-earths-price-review
- The Oregon Group, 20 Oct 2026 (FT, Argus, SMM, customs):
  https://theoregongroup.com/latest-news/japan-yttrium-shortage-china-export-controls/
- Crux Investor, 20 Oct 2026: https://www.cruxinvestor.com/posts/japans-shrinking-yttrium-stockpiles-put-a-premium-on-non-chinese-processors
- Metalnomist, 20 Jan 2026 (Lynas): https://www.metalnomist.com/2026/01/lynas-heavy-rare-earth-plant-anchors.html
- SMM, 17 Apr 2026 (USA Rare Earth yttrium metal):
  https://news.metal.com/newscontent/103862384-USA-Rare-Earth-Produces-Commercial-Grade-Yttrium-Plans-Major-Expansion-by-2030
- China customs, repo table `trade_data/clean_v2/china_monthly_spliced.parquet` (rows RSC-019, RSC-024 and new reads).

These came from search summaries and were not opened: GE Vernova 3Q 2026 8-K (SEC), S&P Global yttrium report
(Oct 2026, 403), the Springer TBC paper, and the ReElement items. Their grades are set accordingly in `yttrium.csv`.
