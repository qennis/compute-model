# Western fab and HBM materials: what a Chinese cut would do to the US AI build-out

**The estimates here are separate estimates, NOT MATCH model outputs.** Only the West-delay numbers quoted from
`../us_cost/US_COST.md` are model output. No model was run. Every number is a row of `fab.csv`:
- F rows are sourced facts.
- M rows are readings of the repo's config and params.
- E rows are inputs to the estimate.
- O rows are outputs of the estimate.

Each row has a source and a grade:
- **A**: official data, a filing, or the actor's own words, opened.
- **B**: reputable press quoting the company or an official, or two outlets that agree.
- **C**: one secondary source, or my arithmetic on A/B data.
- **D**: judgement, recall, or not checked.

The arithmetic is in `fab_estimate.py` (20,000 draws, seed 20261112; it runs in under a second at 230 MB). Its output
is in `fab_estimate_output.txt`. Research date: 2026-11-12. Channel analyst: Western fab and HBM materials.

## The short version

1. **What a cut threatens.** The fabs that make US-bound AI chips sit in Taiwan (TSMC; Arizona wafers are still
   packaged in Taiwan) and Korea (SK hynix and Samsung HBM). Their chemical chains run through Japan and Korea, and
   those chains are fed from China (F34):
   - **Hydrogen fluoride (HF).** Japan takes 97% of its imported HF from China and Korea 76%. The US takes 0.6%
     (F14, A). HF is the base for NF3, WF6 and the fluorocarbon etch gases.
   - **Tungsten for WF6.** China mines 79% of the world's tungsten (F01, A). Korean and Taiwanese tungsten is about
     90% Chinese (F32, C).
   - **Yttria (yttrium oxide) for etch-chamber coatings.** China is nearly the only source, and no non-Chinese oxide
     comes before 2028 (F26, F27).
   - **Magnets inside the tools themselves.** These matter for new fab and HBM capacity (F28, C).
   - **Neon.** Korea's neon was 84% Chinese in 2022 (F20, C).
   - **Gallium and germanium** barely enter AI-logic or DRAM fabs (F35, D).
2. **Episodes so far: the price moved, wafer output did not.**
   - **WF6, 2026.** China cut tungsten powder to Japan to zero for three months (F05, B), and the WF6 price went up
     five-fold (F06, B).
     - The trade press reported that both Japanese WF6 makers had stopped. Central Glass's own filings show it kept
       supplying and raised its guidance (F09, A).
     - No cut to chip output was reported (F12, B).
   - **Yttrium.** It has been licensed since April 2025 (F22, A):
     - US arrivals fell from 333 t to 17 t over comparable 8-month periods (F24, B).
     - Japan's imports fell 74% (F25, B).
     - The price outside China is USD 1,150/kg, against USD 9 inside (F26, B).
     - Chip production has "not been weighed on yet" (F24), but Japanese officials expect bottlenecks by the end of
       2026 (F26).
   - **Earlier shocks ended without lost output**: HF in 2019 and neon in 2022 (F18, F20).
   - **Controls.** China has no control on fluorspar, HF, WF6 or neon (F08, F17, F21). The October 2025 package is
     paused to 10 January 2027 (F23, B). It includes the 0.1% rule and case-by-case review for chip equipment at
     14 nm and below and for 256-layer memory.
3. **Rough delay to the US AI build-out from fab and HBM materials.** These are separate estimates, not model outputs,
   given as median [5-95%] months:

   | Case | Washington holds, year 2 | Washington holds, year 4 | Resolved by a deal (2025-style) |
   |---|---|---|---|
   | Truce collapse (TC: licence squeeze on tungsten, yttrium, magnets) | 0.24 [0.09-0.52] | 0.45 [0.16-1.1] | 0.00 |
   | Broad cutoff (R4: every Chinese input, incl. HF, WF6 gas, neon) | **1.6 [0.8-2.9]** | **2.5 [1.2-4.7]** | 0.09 [0-0.4] |

   The part of these the model does not count at all (yttria, neon, magnets in tools):
   - TC: 0.19 [0.06-0.43] at year 2.
   - R4: **0.73 [0.30-1.5]** at year 2 and 1.5 [0.6-3.4] at year 4.
4. **Dollars.** These are separate estimates, not model outputs:
   - **The material bill does not matter.** The extra WF6 spend attributable to US AI chips is about USD 0.05bn a year
     under TC and 0.12bn under R4 (O.usd.wf6, D).
   - **What matters is chips that are not made.** As a scale only, the R4-holds delay at year 2 is about USD 100bn
     [50-175] of big-four capex (USD 61bn a month, F37, C). That money is spent later, not lost.
5. **Can AI buyers pay their way through? For gases and chemicals, mostly yes. For yttria and for a licence aimed at
   chip end uses, no.**
   - **Gases and chemicals.**
     - They are a few percent of chip cost.
     - AI wafers are a minority of what these fabs make. HBM is about 20% of DRAM wafers (F33, B).
     - So fabs push a shortage onto NAND, commodity DRAM and mature logic first, and AI buyers pay. All three episodes
       on record went this way.
     - The limits:
       - New suppliers take 18-24 months to qualify (F11, B), so money moves supply only among suppliers already
         qualified.
       - In R4 everything is short at once, so there is less room to shift the shortage.
   - **Yttria.** It is close to 100% Chinese, and aerospace bids for the same oxide. A price 128 times China's has not
     created supply.
   - **A licence that names the end use.** The October 2025 rule's case-by-case review names advanced-chip end uses.
     Paying more cannot buy around a refusal aimed at you.
6. **Against the model.**
   - The model already cuts tungsten for the chips layer under TC and R4, and HF under R4 only (M01).
   - **TC.** My estimate gives 0.03 months for WF6, which matches the model's median of 0. The unmodelled TC channels
     add about **0.2 months** at year 2 (0.4 at year 4). That does not change the article's sentence that the minerals
     China has restricted barely slow the US build-out.
   - **R4.** The fab channels alone give about **1.6 months** at year 2. That is more than the model's 0.9 months for
     every input together. The part the model does not count (0.7 months) is on its own close to the model's whole R4
     West delay.

## 1. The facts

### China's share, direct and embedded

| Input | Where China sits | Value | Grade | Row |
|---|---|---|---|---|
| Tungsten (for WF6, contacts and word lines) | World mine output | 79% (67 of 85 kt) | A | F01 |
| | Korean and Taiwanese tungsten imports | about 90-95% | C | F32 |
| | Chinese WF6 gas exports | about 500 t a year (210.9 t Jan-May 2026), about 5-6% of world WF6 | B | F07 |
| | Non-Chinese WF6 resting on Chinese feed | 0.6 / 0.8 / 0.95 | C | E.w.feed |
| WF6 makers | Japan 20-30% of capacity; Korea (SK Materials) 15-25% of output; China 25-35% (B18: nearly 50%) | | B | F03 |
| | Samsung and SK hynix bought about 80% of their WF6 from Japan | | C | F04 |
| HF (base for NF3, WF6, etch gases, cleans) | Japan's HF imports; Korea's; US's | 97%; 76%; 0.6% (Mexico 83%) | A | F14 |
| | Korean purifiers' anhydrous HF feed | about 90% | C | F15 |
| | World fluorspar mining | 60% | A | F17 |
| NF3 | Mixed trade line, no usable figure; the Chinese hold is upstream at HF | | C | F19 |
| Yttria / YF3 coatings | Yttrium oxide | nearly all Chinese; no non-Chinese oxide before 2028 | C | F27, E.y.cn |
| Neon | Korea's neon imports | 18% (2018) to 84% (2022) | C | F20 |
| Magnets and other rare earths in tools | EUV/DUV stages, turbopumps, CMP ceria, implant | "about 30% of TSMC's 7 nm-and-below consumables" from China (one analyst) | C | F28 |
| Gallium, germanium | Little or none in AI-logic or DRAM fabs (germane for SiGe, grams per wafer) | | D | F35 |

**The embedded route is the main one.** The US itself imports almost no Chinese HF or WF6. The exposure comes through:
- Japanese and Korean chemical makers (Stella Chemifa, Morita, Soulbrain, Kanto Denka, Central Glass, SK Materials);
- Japanese coating and parts makers (AGC, Mitsui Kinzoku);
- the Taiwanese and Korean fabs they supply.

Arizona does not escape this for AI chips. TSMC Arizona's chemical supply has not been sourced. Its Blackwell wafers are
still packaged in Taiwan until Amkor's Arizona plant opens in 2027-28 (F34, B).

### US and allied dependence

- **The fabs that matter.** US data centres get almost all their accelerators from TSMC Taiwan and their HBM from
  SK hynix and Samsung in Korea, with some from Micron (F34, B).
- **HBM's share of memory output.** HBM is about 20% of DRAM wafer capacity in 2026 and nearly 30% next year (F33, B).
  The other 70-80% is lower-value output, which a fab short of a gas would cut first.
- **WF6.** It is under 5% of chip cost, but it has no short-run substitute in logic and DRAM. Molybdenum replaces it in
  NAND only (B4, C).
- **HF.** It has no substitute in etch and clean (the model's `west.hf.design_out` is 0).

### Stocks

| Input | Stock | Grade | Row |
|---|---|---|---|
| WF6 chain | Japanese makers ran 5-6 months on feed in hand after the January 2026 cut; fab-level stock not found | B | E.w.stock (2 / 5 / 8 months) |
| HF and fluorochemicals | Not found; model row 1 / 2 / 6 is unsourced | D | E.h.stock (1 / 2 / 4) |
| Yttria coatings | Inventory plus coating life on parts in service. Japan cut deeply from about January 2026 and expects bottlenecks around year-end, about 10-12 months later | C | E.y.stock (3 / 6 / 12) |
| Neon | Stocks and recycling built up after 2022; not measured | D | E.n.params (2 / 4 / 8) |
| Magnets for tools | ASML "well prepared" (headline only) | C/D | E.mag (3 / 6 / 12) |

### Non-Chinese capacity and when it can grow

- **Tungsten.**
  - Almonty's Sangdong mine in Korea started processing in July 2026. Its oxide plant comes in 2028 (F13, B).
  - Non-Chinese mine output is about 18 kt a year (F01).
  - WF6 needs about 2,800 t of tungsten a year outside China. That is about 15% of non-Chinese mine output (C, my
    arithmetic: about 4,500 t of WF6 x 0.62 tungsten by mass).
  - So a high WF6 price can pull feed away from carbide tooling, which is 60% of US tungsten use (US_EXPOSURE.md).
    That is what happened in 2026 (F09, F10).
- **HF.**
  - Mexico supplies 83% of US HF (F14, A).
  - Korea's 50,000 t a year plant at Ulsan, due in Q4 2026, covers about half of Korean demand (F15, C).
  - In 2019 Korea replaced Japanese HF within 2-4 quarters (F18).
- **Yttria.** No non-Chinese oxide before 2028 (F27, C). Lynas's heavy rare-earth output is Dy and Tb.
- **Neon.** Recovery units at air-separation plants (Korea's POSCO and TEMC after 2022). The 2022 shock was absorbed
  inside a year (F20).

### Substitutes

- WF6: molybdenum in NAND only.
- HF: none.
- Yttria: alternative coatings (YOF, alumina, other oxides) and longer intervals between recoats. These cost yield and
  particles rather than stopping the tool. I found no source on how far they reach (E.y.ess, D).
- Neon: recycling, which Gigaphoton and Cymer lasers support.

### Actual controls and episodes so far

| Date | Event | Grade | Row |
|---|---|---|---|
| 2019 | Japan curbs HF to Korea. Korea switches to Chinese HF (52% to 75%) with no reported output loss | B/C | F18 |
| 2022 | Ukraine neon lost. Korea switches to Chinese neon (84%) with no output loss | C | F20 |
| Feb 2025 | China licenses tungsten (Ann. 10); controlled intermediates -42% in 2025 | A/B | B4 |
| Apr 2025 | China licenses Y, Sc, Sm, Dy, Tb, Gd, Lu (Ann. 18). Still in force | A | F22 |
| Oct 2025 | 0.1% rule and case-by-case review for advanced-chip equipment and memory (Ann. 61). Paused; pause extended on 9 Nov 2026 to 10 Jan 2027 | B | F23 |
| Jan-Apr 2026 | Japan-directed controls. Chinese tungsten powder to Japan zero for Feb-Apr | B | F05 |
| 2026 | WF6 from CNY 0.3m to 1.5m/t. Central Glass keeps supplying and raises guidance. No chip output cut | A/B | F06, F09, F12 |
| Feb 2026 | Reuters: yttrium about 69x a year earlier. Two North American coating firms paused. Chips not yet hit | B | F24 |
| May 2026 | Anhydrous HF +40% for Korean purifiers, attributed to Hormuz and sulphur, not a Chinese control | B | F16 |
| H1 2026 | Japan's yttrium imports -74%. AGC (chip-tool coatings) not yet disrupted. Firms drawing down inventories | B | F25 |
| Oct 2026 | Japanese officials: yttrium stocks running out, bottlenecks possible by year-end | B | F26 |

## 2. The separate estimate (not a model output)

### Arithmetic

**Gases, chemicals and coatings.** For each of WF6, HF, yttria and neon, in month m after the cut:

    short(m) = share at risk x depth x max(0, 1 - m / R)    (0 while chain stocks last, m < S; 0 after a deal)
    ai(m)    = short(m) x essential x (1 - protect)          (share of AI wafer output lost)
    delay    = sum over months of ai(m) x bind               (months behind; chips land lead months later,
                                                              and months landing after year 2 or 4 are not counted)

- **Protect** is the share of the shortfall that fabs push onto non-AI wafers or win by outbidding:
  - TC: 0.5 / 0.8 / 0.95 (C, on the three episodes).
  - R4: 0.3 / 0.6 / 0.85 (D).
- **Bind** is the share of a chip shortfall that becomes a compute shortfall: 0.3 / 0.7 / 1 (D). The model's
  `west.chip_margin` is -0.2 / 0 / 0.2. Power or sites bind in part of the draws. In the model's default run
  (`west_hardware: true`) chips are built from inputs it cuts (tungsten, HF), so bind is endogenous there: the chip
  margin and the power path decide it. Only the chip gate (`(1 + chip_margin) x power`) is exogenous.
- **Combining the channels.** They are combined month by month as 1 - product(1 - ai), so a wafer short of two inputs
  is not counted twice.

**Magnets in fab tools.** These slow new capacity, not the output of existing fabs:

    delay = k x c x G x bind x (share of tool shipments that fall inside the shortage)

- k is the months of tool slip: TC 0 / 0.25 / 1, R4 0.25 / 1 / 3 (D).
- c is the share of AI-chip output growth that comes from new capacity: 0.5 / 0.7 / 0.9 (D).
- G is AI-chip output growth from month 9 to the horizon, at 30 / 50 / 80% a year (D).

**Central R4, Washington holds, year 2, by hand:**
- **HF.**
  - Share at risk: 0.8 Chinese x 0.8 not rerouted = 0.64.
  - Recovery over 12 months after 2 months of stock: 0.64 x 4.2 = 2.7 material-months.
  - x 0.8 essential x 0.4 not protected x 0.7 bind = **0.6** (draw median 0.49).
- **WF6.**
  - Share at risk: 0.8 feed x 0.8 + 0.06 Chinese gas = 0.70.
  - After 5 months of stock, months 5-12: 0.70 x 2.0 = 1.4.
  - x 0.9 x 0.4 x 0.7 = **0.36** (median 0.36).
- **Yttria.**
  - Share at risk: 0.81.
  - After 6 months of stock, only months up to 15 count (9 months of lead time before year 2): 0.81 x 5.1 = 4.1.
  - x 0.3 essential x 0.5 x 0.7 = **0.43** (median 0.27).
- **Magnets in tools.** 1 x 0.7 x 0.66 x 0.7 = **0.32** (median 0.39).
- **Neon.** 0.02.
- **Total.** Sum about 1.6. The combined median is 1.63.

**Central TC, Washington holds, year 2, by hand** (central products, then the draw medians, as in the R4 block):
- **Tungsten and WF6.** Most of the feed is already withheld or rerouted today:
  - 0.8 x (1 - 0.45) x (1 - 0.4) = 0.26 at risk, x 0.75 depth.
  - With 5 months of stock and 80% protection: **0.05** (draw median 0.03).
- **Yttria.** 0.9 x (1 - 0.6 already withheld) x 0.75 = 0.27 at risk: **0.11** (median 0.06).
- **Magnets in tools.** **0.08** (median 0.11).
- **Total.** Sum about 0.24. The combined median is 0.24.

### Results

Months, median [5-95%]. P(>1) is the share of draws above one month.

| Case | Channel | Year 2 | Year 4 | P(>1), year 2 |
|---|---|---|---|---|
| TC, holds | WF6 / tungsten (in the model) | 0.03 [0-0.17] | 0.04 | 0 |
| | Yttria coatings | 0.06 [0-0.22] | 0.10 | 0 |
| | Magnets in tools | 0.11 [0.03-0.29] | 0.25 | 0 |
| | **All** | **0.24 [0.09-0.52]** | **0.45 [0.16-1.09]** | 0 (7% at year 4) |
| TC, deal | All | 0.00 | 0.00 | 0 |
| R4, holds | WF6 / tungsten (in the model) | 0.36 [0.06-1.05] | 0.41 | 6% |
| | HF and fluorochemicals (in the model) | 0.49 [0.16-1.17] | 0.52 | 9% |
| | Yttria coatings | 0.27 [0.03-0.79] | 0.46 | 2% |
| | Neon | 0.02 [0-0.13] | 0.02 | 0 |
| | Magnets in tools | 0.39 [0.13-0.91] | 0.88 | 3% |
| | **All** | **1.63 [0.81-2.86]** | **2.49 [1.23-4.70]** | 88% |
| | Not in the model (yttria, neon, tools) | 0.73 [0.30-1.49] | 1.47 [0.59-3.41] | 25% |
| R4, deal | All | 0.09 [0-0.40] | 0.09 | 0 |

**"Washington holds" vs "deal".**
- In a deal, flows come back in 1-4 months (TC) or 1-6 months (R4) (2025 record, `../retaliation_holds/episodes.md`).
  That is inside the stocks for everything except HF, so a deal costs almost nothing.
- Holding is what makes R4 matter. Three channels have slow clocks:
  - **Yttria**: no non-Chinese oxide until 2028.
  - **Magnets in tools**: the delay compounds, because capacity delayed is output delayed every quarter after.
  - **WF6**: new suppliers take 18-24 months to qualify.
- **Unlike most channels, the delay grows from year 2 to year 4** (1.6 to 2.5 under R4).

**Dollars.**
- **The material premium is negligible.** WF6 is the only fab material with a sourced price path. At CNY 300,000/t
  (early 2026) on about 9,000 t, x 0.6 used outside China, x a premium of 2x the early-2026 price (TC; 4x under R4,
  E.wf6.prem), x 0.15 AI share, x 0.6 US share, the extra spend is USD 0.05bn
  a year under TC and 0.12bn under R4 (D).
- **The real cost is chips not made.** As a scale, 1.6 months of big-four capex is about USD 100bn [50-175], spent
  later rather than lost. Lost revenue and idle shells are not priced: no source splits them.

### Can AI buyers pay their way through?

**Gases and wet chemicals (HF, NF3, WF6, neon): mostly yes.**
- **The cost is small.** They are a few percent of chip cost, and the US-AI share of the WF6 bill is under USD 0.15bn a
  year.
- **AI is a minority of the wafers.** HBM is about 20% of DRAM wafers (F33), and AI logic is a minority of TSMC's wafers
  (D). Fabs can let NAND, commodity DRAM and mature logic absorb a shortfall far larger than the AI share.
- **The record agrees.** In 2019 (HF), 2022 (neon) and 2026 (WF6, a five-fold price), volumes held (F12, F18, F20).
- **Where it fails:**
  - When the shortfall exceeds the non-AI share. That happens only in R4, at high shares at risk.
  - When the only supply left is unqualified. Qualification takes 18-24 months (F11), so money moves supply among
    suppliers already qualified but does not qualify new ones quickly.

**Yttria: no.**
- The oxide is close to 100% Chinese.
- Aerospace is a high-value rival buyer (F24).
- A price 128 times China's (F26) has not produced supply.
- What money can do is raise the share of the scarce coating going to AI etch tools (protect 0.5-0.6). It cannot create
  coating.

**A licence aimed at the end use: no.**
- Ann. 61's case-by-case review names 14 nm-and-below logic, 256-layer-and-up memory and their equipment (F23).
  A licence refused for that end use cannot be outbid.
- This is the TC channel I would watch. If the pause lapses after 10 January 2027 without a deal, magnets and parts for
  tools that make AI chips and HBM are the named target.
- My TC estimate treats this as a tool-delivery slip of about a week at the centre (k = 0.25 months), because Sm, Dy and
  Tb have been licensed since April 2025 with no reported tool delay. This is the least-sourced part of the estimate
  (D).

## 3. Next to what the model already counts

- **What the model has.** A chips hardware layer with tungsten and HF (M01, A).
  - TC cuts tungsten, at `retal.TC.depth` with cascade 1.
  - R4 cuts tungsten and HF at 1.0.
  - Yttria in fab tools, neon and magnets in fab tools are not in the model.
  - Yttrium appears only as a gas-turbine input under the off flag `west_gas_inputs`.
- **TC.**
  - The model gives 0 at the median. My WF6-only TC estimate (0.03 months) agrees: most of the tungsten feed is
    already withheld or rerouted, and fabs protect AI wafers.
  - Adding the channels the model lacks gives about **0.2 months at year 2** and 0.4 at year 4. The 95th percentile is
    about 1 month at year 4.
  - That does not change the article's sentence. It is about twice the optics analyst's TC addition (about 0.1 months,
    `optics.md`, after that file left out InP and Faraday crystals, which the model's TC already cuts).
- **R4.**
  - The model's 0.9 months at year 2 covers every input. This estimate gives **1.6 months for the fab channels alone**,
    and 0.7 of it comes from channels the model does not count.
  - With the optics analyst's 1.8 months for optics alone, the two unmodelled or under-modelled channels together
    would put R4's West delay at roughly 3 months at year 2, against the model's 0.9. I add them only as an order of
    magnitude: optics and fab overlap through bind, which applies to both.
  - I did not check in a run how much of the model's 0.9 months comes from its chips layer. The diagnostic in section 4,
    item 1, would show it.
- **Why the model may be low on HF and tungsten under R4.** This comes from reading `params/west.csv`, not from a run.
  - `west.hf.supply_ratio0` 0.6 / 1.2 / 1.8 and `west.hf.outbid` 0 / 0.3 / 1 are copied from the tungsten placeholders
    (M02). Under `west.supply_slack` (1 / 1.5 / 2) that gives HF about 80% spare supply at the centre.
  - At the acid stage that is plausible: chip use is a few percent of world HF (B10). At the electronic-grade stage
    (Japanese and Korean purifiers) it is not sourced.
  - `west.hf.soften_full_q` 2 / 6 / 12 quarters fits B10 and this estimate's 6 / 12 / 24 months.
- **The model counts what this estimate does not**: catch-up and the chip margin over time. Each shrinks a delay in
  months.

## 4. How we would add this to the model (design only; no edits made)

Proposals for the MODELER and Quinn, in order of value.

1. **Run a diagnostic before changing anything.** Run R4 with only `{tungsten: 1.0, hf: 1.0, cascade: 1.0}`, and TC
   with only `{tungsten: retal.TC.depth, cascade: 1.0}`. This shows how much of the 0.9 months comes from the chips
   layer today. If it is near zero, the HF placeholders (item 3) are the reason, not the evidence.
2. **Add yttria as a chips-layer input (`yttria_fab`), separate from the gas-turbine row `west.yttrium`.** It shares
   the evidence but not the buyer.
   - `china_share` 0.8 / 0.9 / 1 (C).
   - `pre_cut` 0.3 / 0.6 / 0.9 (B: F24-F26). The control is live, outside the truce.
   - `stock_months` 3 / 6 / 12 (C).
   - `soften_full_q` 4 / 8 / 12 quarters (C, F27).
   - `design_out` 0.2 / 0.5 / 0.8 after `design_lag_q` 2 / 4 / 8 (D). This stands in for alternative coatings, since
     layer inputs are complements in the model.
   - `dc_share` 0.05 / 0.1 / 0.3 (D).
   - `outbid` capped at 0 / 0.2 / 0.5, because aerospace bids too.
   - Put it in `soften_delayed` and `outbid_upstream`.
   - Cut it in TC at `retal.TC.depth.ree` (it is an Ann. 18 element) and in R4 at 1.0.
   - It is also the natural home for Quinn's request to add yttrium. The turbine flag can stay as it is.
3. **Fix the HF placeholders.**
   - `supply_ratio0` to about 0.8 / 1.0 / 1.3, for electronic-grade purification, not acid.
   - `outbid` to 0 / 0.3 / 0.6.
   - Re-read `dc_share` as the AI share of the fabs' wafers. F33 supports about 0.2 for DRAM. Keep 0.05 / 0.15 / 0.4.
   - Keep HF out of TC: no Chinese control exists (F17). A "fluorspar licensing" case is speculation (one analysis, C)
     and belongs in the scenario text, not the default.
4. **Adopt B18's WF6 node rows.** B18 already proposes them:
   - `node.JP.wf6.share` 0.35 / 0.5 / 0.6;
   - `node.JP.wf6.stock_q` 1.5 / 2 / 4;
   - `node.JP.wf6.passthrough` 0.2 / 0.6 / 1.0.

   Also widen `node.JP.tungsten.upstream`. Central Glass's filings (F09, A) say the Japanese node was repriced, not
   stopped. That is the A-grade evidence for partial pass-through.
5. **Add a tool-slip mechanism for new chip capacity.**
   - The chip gate (`(1 + chip_margin) x power`) is exogenous, but chips are built from inputs the model cuts
     (tungsten, HF), so a material shortfall already lowers chips. What nothing slows is the gate's own growth.
     That needs a delay row:
     - `west.hw.chips.tool_slip_q`: TC 0 / 0.1 / 0.3, R4 0.1 / 0.3 / 1 quarters (D).
     - `west.hw.chips.capacity_share`: 0.5 / 0.7 / 0.9 (D).
   - These shift the capacity-driven part of chip-supply growth while the magnet inputs (`dy_magnet`, `nd_magnet` with
     cascade 1) are short after stocks.
   - This is the one channel whose delay grows with time, so it matters most for year 4.
   - Its evidence is weakest. An interview question for the experts list would be the cheapest source: "How many
     weeks of tool delivery did the 2025 Sm, Dy and Tb licensing cost, and what would Ann. 61's end-use review cost?"
6. **Leave out neon, gallium and germanium in the fab.** Neon is 0.02 months, and gallium and germanium have negligible
   fab use for AI chips (F35). Say so in the scope note.
7. **Deal vs holds needs nothing new.** `TCf` already eases the cut when the US folds. A check that `TCf` with a
   one-quarter fold gives near-zero chips-layer delay would be enough.

## 5. Gaps and cautions

- **No fab-level stock figure** for HF, WF6, yttria-coated parts or neon at TSMC, Samsung, SK hynix or Micron. The
  stock rows are B (WF6 makers) or C/D.
- **Taiwan's HF and neon origin shares were not found.** I assume Taiwan looks like Korea. TSMC makes nearly all
  US-bound accelerators, so this is the biggest gap.
- **Several sources were not opened.** gasworld, Reuters and Malay Mail returned 403. Reuters was read through Kitco and
  the FT through Börsen-Zeitung. Bloomberg was a headline only.
- **The weakest inputs.** Protect, bind, essentiality for yttria, and the whole magnets-in-tools channel are judgement
  (D). Most of the range comes from them.
- **Sulphuric acid.** One AI-assisted blog says China halted sulphuric acid exports from May 2026 (F36, C). TrendForce
  blames Hormuz. Not used.
- **Out of scope here.**
  - Scandium shortages (F31, B) hit RF filters, not AI accelerators or HBM.
  - Cerium oxide for CMP is not on a Chinese control list. France supplies 64% of Japan's.

Sources opened today: Fastmarkets (7 Jul 2026); TrendForce (19 May 2026; 17 Aug 2026; 13 Oct 2025); Kitco relaying
Reuters (26 Feb 2026); Börsen-Zeitung (20 Oct 2026). Search results only: S&P Global and Benchmark (pause extension);
Tom's Hardware and iConnect007 (Arizona packaging); TrendForce (HBM wafer share); Bloomberg headline (ASML).
Everything else comes from rows already in the repo (`sourcing/B4.md`, `B10.md`, `B11.md`, `B18.md`, `params/west.csv`,
`configs/toy.yaml`, `evidence/tables/evidence.csv`).
